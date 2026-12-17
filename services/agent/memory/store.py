"""Memoria persistente independiente de Brasaland."""

import os
import sqlite3
import time
import uuid
from pathlib import Path
from contextlib import contextmanager
from services.agent.memory.policy import contains_forbidden
from services.agent.guardrails import unsafe_text, record_event


class MemoryStore:
    def __init__(self, path=None, ttl=90*86400,
                 pending_ttl=86400, max_entries=100, conversation_id="default"):
        self.path = Path(path or os.getenv(
            "AGENT_MEMORY_DB",
            "data/runtime/agent_memory.sqlite"
        ))
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.ttl = ttl
        self.pending_ttl = pending_ttl
        self.max_entries = max_entries
        self.conversation_id = conversation_id

        with self.transaction() as db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    owner TEXT NOT NULL,
                    fact_key TEXT NOT NULL,
                    value TEXT NOT NULL,
                    updated_at INTEGER,
                    expires_at INTEGER,
                    PRIMARY KEY(owner, fact_key)
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS pending (
                    owner TEXT PRIMARY KEY,
                    conversation_id TEXT NOT NULL DEFAULT 'default',
                    proposal_id TEXT UNIQUE,
                    fact_key TEXT, value TEXT, origin TEXT,
                    created_at INTEGER, expires_at INTEGER
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS audit (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner TEXT, proposal_id TEXT,
                    conversation_id TEXT NOT NULL DEFAULT 'default',
                    fact_key TEXT, value TEXT, origin TEXT,
                    decision TEXT, timestamp INTEGER
                )
            """)

            legacy = not any(
                row["name"] == "conversation_id"
                for row in db.execute("PRAGMA table_info(pending)")
            )
            if legacy:
                db.execute(
                    "ALTER TABLE pending ADD COLUMN conversation_id "
                    "TEXT NOT NULL DEFAULT 'legacy'"
                )
            if not any(
                row["name"] == "conversation_id"
                for row in db.execute("PRAGMA table_info(audit)")
            ):
                db.execute(
                    "ALTER TABLE audit ADD COLUMN conversation_id "
                    "TEXT NOT NULL DEFAULT 'legacy'"
                )
                db.execute(
                    "UPDATE audit SET origin = fact_key || ': ' || value"
                )
            if legacy:
                for row in db.execute("SELECT * FROM pending").fetchall():
                    old = dict(row)
                    old["origin"] = f'{old["fact_key"]}: {old["value"]}'
                    self._audit(db, old, "discarded", int(time.time()))
                db.execute("DELETE FROM pending")

    @contextmanager
    def transaction(self):
        db = sqlite3.connect(str(self.path), timeout=30)
        db.row_factory = sqlite3.Row
        try:
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def _audit(self, db, p, decision, now):
        db.execute("""
            INSERT INTO audit (
                owner, proposal_id, fact_key, value,
                origin, decision, timestamp, conversation_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            p["owner"], p["proposal_id"], p["fact_key"],
            p["value"], p["origin"], decision, now, p["conversation_id"]
        ))

    def _cleanup(self, db, now):
        rows = db.execute(
            "SELECT * FROM pending WHERE expires_at <= ?",
            (now,)
        ).fetchall()

        for row in rows:
            self._audit(db, row, "expired", now)

        db.execute(
            "DELETE FROM pending WHERE expires_at <= ?",
            (now,)
        )
        db.execute(
            "DELETE FROM memories WHERE expires_at <= ?",
            (now,)
        )

    def cleanup(self):
        with self.transaction() as db:
            self._cleanup(db, int(time.time()))

    def read(self, owner):
        with self.transaction() as db:
            self._cleanup(db, int(time.time()))
            return [dict(row) for row in db.execute(
                "SELECT * FROM memories WHERE owner = ?",
                (owner,)
            ).fetchall()]

    def get_pending(self, owner):
        with self.transaction() as db:
            self._cleanup(db, int(time.time()))
            row = db.execute(
                "SELECT * FROM pending WHERE owner = ? AND conversation_id = ?",
                (owner, self.conversation_id)
            ).fetchone()
            return dict(row) if row else None

    def propose(self, owner, fact_key, value, origin):
        # Requiere validacion previa de la politica.
        if unsafe_text(
            f"{fact_key} {value} {origin}".replace("-", " ")
        ):
            record_event("memory_write", "security", "block")
            return None

        if contains_forbidden(f"{fact_key} {value} {origin}"):
            return None
        origin = f"{fact_key.replace('-', ' ')}: {value}"
        now = int(time.time())

        with self.transaction() as db:
            self._cleanup(db, now)

            if db.execute(
                "SELECT 1 FROM pending WHERE owner = ?",
                (owner,)
            ).fetchone():
                return None

            existing = db.execute("""
                SELECT value FROM memories
                WHERE owner = ? AND fact_key = ?
            """, (owner, fact_key)).fetchone()

            if existing and existing["value"] == value:
                return None

            p = {
                "owner": owner,
                "conversation_id": self.conversation_id,
                "proposal_id": uuid.uuid4().hex,
                "fact_key": fact_key,
                "value": value,
                "origin": origin,
                "created_at": now,
                "expires_at": now + self.pending_ttl
            }

            db.execute("""
                INSERT INTO pending (
                    owner, conversation_id, proposal_id, fact_key,
                    value, origin, created_at, expires_at
                ) VALUES (
                    :owner, :conversation_id, :proposal_id, :fact_key,
                    :value, :origin, :created_at, :expires_at
                )
            """, p)

            self._audit(db, p, "proposed", now)
            return p

    def resolve(self, owner, proposal_id, decision):
        if decision not in {
            "approved", "rejected", "discarded", "edited"
        }:
            raise ValueError("Decision no valida")

        now = int(time.time())

        with self.transaction() as db:
            self._cleanup(db, now)

            p = db.execute("""
                SELECT * FROM pending
                WHERE owner = ? AND proposal_id = ? AND conversation_id = ?
            """, (owner, proposal_id, self.conversation_id)).fetchone()

            if not p:
                return False

            self._audit(db, p, decision, now)

            if decision == "approved":
                db.execute("""
                    INSERT INTO memories VALUES (?, ?, ?, ?, ?)
                    ON CONFLICT(owner, fact_key) DO UPDATE SET
                        value = excluded.value,
                        updated_at = excluded.updated_at,
                        expires_at = excluded.expires_at
                """, (
                    owner, p["fact_key"], p["value"],
                    now, now + self.ttl
                ))

                db.execute("""
                    DELETE FROM memories
                    WHERE owner = ? AND fact_key NOT IN (
                        SELECT fact_key FROM memories
                        WHERE owner = ?
                        ORDER BY updated_at DESC, fact_key
                        LIMIT ?
                    )
                """, (owner, owner, self.max_entries))

            db.execute(
                "DELETE FROM pending WHERE owner = ?",
                (owner,)
            )
            return True

    def audit_history(self, owner):
        with self.transaction() as db:
            self._cleanup(db, int(time.time()))
            return [dict(row) for row in db.execute(
                "SELECT * FROM audit WHERE owner = ? ORDER BY id",
                (owner,)
            ).fetchall()]
