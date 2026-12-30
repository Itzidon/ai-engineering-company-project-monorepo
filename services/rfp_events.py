"""Brasaland — Real-time RFP notifications using SSE."""

import asyncio
import json
from collections import deque
from datetime import UTC
from threading import Lock
from time import time
from uuid import uuid4

from fastapi import Depends, Header
from fastapi.responses import StreamingResponse


class Journal:
    def __init__(self, capacity=512):
        self.events = deque(maxlen=capacity)
        self.lock = Lock()
        self.listeners = set()
        self.origin = uuid4().hex

    def publish(self, ticket, meta):
        if ticket.status not in ("analizando", "analyzing"):
            return

        created = ticket.created_at

        if created.tzinfo is None:
            created = created.replace(tzinfo=UTC)

        data = {
            "ticket_id": ticket.ticket_id,
            "rfp_id": ticket.rfp_id,
            "client_name": meta.get("client_name"),
            "location": meta.get("location"),
            "service_type": meta.get("service_type"),
            "status": "analyzing",
            "created_at": created.astimezone(UTC).isoformat(),
        }

        with self.lock:
            if any(row[1] == ticket.ticket_id for row in self.events):
                return

            if len(self.events) == self.events.maxlen:
                self.origin = self.events[0][0]

            self.events.append((
                uuid4().hex,
                ticket.ticket_id,
                ticket.owner,
                json.dumps(data, ensure_ascii=False),
            ))

            for loop, wake in self.listeners:
                if not loop.is_closed():
                    loop.call_soon_threadsafe(wake.set)

    async def stream(self, owner, marketing, cursor, expires):
        wake = asyncio.Event()
        listener = (asyncio.get_running_loop(), wake)

        with self.lock:
            self.listeners.add(listener)

            if not cursor:
                cursor = (
                    self.events[-1][0]
                    if self.events
                    else self.origin
                )

        try:
            yield f"id: {cursor}\n: connected\n\n"

            while time() < expires:
                wake.clear()

                with self.lock:
                    rows = list(self.events)
                    origin = self.origin

                ids = [origin] + [row[0] for row in rows]

                if cursor not in ids:
                    cursor = origin
                    yield (
                        f"id: {origin}\n"
                        "event: replay_gap\n"
                        "data: {}\n\n"
                    )

                for cursor, _, user, data in rows[ids.index(cursor):]:
                    if time() >= expires:
                        return

                    if marketing or user == owner:
                        yield (
                            f"id: {cursor}\n"
                            "event: rfp_ticket_created\n"
                            f"data: {data}\n\n"
                        )

                try:
                    await asyncio.wait_for(
                        wake.wait(),
                        timeout=min(15, expires - time()),
                    )
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"

        finally:
            with self.lock:
                self.listeners.discard(listener)


journal = Journal()


def register(router, identity):
    @router.get("/events")
    async def events(
        user=Depends(identity),
        last_event_id: str | None = Header(None),
    ):
        cursor = last_event_id

        if cursor and (len(cursor) != 32 or not cursor.isalnum()):
            cursor = "invalid"

        return StreamingResponse(
            journal.stream(
                user[0],
                user[1],
                cursor,
                user[2],
            ),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache, no-transform",
                "X-Accel-Buffering": "no",
            },
        )
