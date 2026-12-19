import logging
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from services.database import get_engine
from sqlmodel import JSON, Column, Field, Session, SQLModel

from services.rfp_events import journal
from .agents import metadata
from .graph import graph, on_valid

ROOT = Path(__file__).resolve().parents[3]


def now():
    return datetime.now(UTC)


def uid():
    return str(uuid4())


class RfpMetadata(SQLModel, table=True):
    __tablename__ = "rfp_metadata"
    rfp_id: str = Field(default_factory=uid, primary_key=True)
    fields: dict = Field(default_factory=dict, sa_column=Column(JSON))


class Ticket(SQLModel, table=True):
    __tablename__ = "rfp_ticket"
    ticket_id: str = Field(primary_key=True)
    rfp_id: str = Field(foreign_key="rfp_metadata.rfp_id")
    owner: str = Field(index=True)
    raw_pdf_path: str
    status: str = "analizando"
    created_at: datetime = Field(default_factory=now)
    updated_at: datetime = Field(default_factory=now)
    reason: str = ""
    error: str = ""
    attempt: str = Field(default_factory=uid)
    handoff: dict | None = Field(default=None, sa_column=Column(JSON))


class DepartmentSection(SQLModel, table=True):
    __tablename__ = "rfp_department_section"
    ticket_id: str = Field(foreign_key="rfp_ticket.ticket_id", primary_key=True)
    department_id: str = Field(primary_key=True)
    contact: str
    key_aspects: dict = Field(sa_column=Column(JSON))


def run(ticket_id, attempt, path):
    def notify(md):
        try:
            fields = metadata(md)

            with Session(get_engine()) as db:
                ticket = db.get(Ticket, ticket_id)

                if ticket and ticket.attempt == attempt:
                    journal.publish(ticket, fields)

        except Exception:
            logging.exception(
                "RFP notification failed for %s",
                ticket_id,
            )

    try:
        token = on_valid.set(notify)

        try:
            result = graph.invoke({
                "ticket_id": ticket_id,
                "path": str(ROOT / path),
            })
        finally:
            on_valid.reset(token)
        with Session(get_engine()) as db:
            t = db.get(Ticket, ticket_id, with_for_update=True)
            if t.attempt != attempt or t.status != "analizando":
                return
            t.reason = result["decision"]["reason"]
            if result["decision"]["valid"]:
                db.get(RfpMetadata, t.rfp_id).fields = result["meta"]
                for section in result["sections"]:
                    db.add(DepartmentSection(ticket_id=ticket_id, **section))
                t.handoff = {**result["handoff"], "trace": sorted(result["trace"], key=lambda e:e["timestamp"])}
                t.status = "analisis_completo"
            else:
                t.status = "descartado"
            t.updated_at = now()
            db.commit()
    except Exception as exc:
        logging.error("RFP %s: %s", ticket_id, type(exc).__name__)
        with Session(get_engine()) as db:
            t = db.get(Ticket, ticket_id, with_for_update=True)
            if t and t.attempt == attempt and t.status == "analizando":
                t.error = "Análisis interrumpido. Comprueba que el PDF tiene texto legible y reintenta."
                t.updated_at = now()
                db.commit()
