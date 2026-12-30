import asyncio
import json
import unittest

from datetime import UTC, datetime
from time import time
from types import SimpleNamespace
from unittest.mock import patch

from fastapi import FastAPI, Header, HTTPException

from services import rfp_events


def make_ticket(key="tkt_0192"):
    return SimpleNamespace(
        ticket_id=key,
        rfp_id="rfp_0088",
        owner="7",
        status="analizando",
        created_at=datetime.now(UTC),
    )


META = {
    "client_name": "Andes Tech Solutions",
    "location": "Medellín",
    "service_type": "recurring_catering",
}


class TestSSE(unittest.IsolatedAsyncioTestCase):

    def test_payload(self):
        journal = rfp_events.Journal()
        ticket = make_ticket()

        journal.publish(ticket, META)

        payload = json.loads(journal.events[0][3])

        self.assertEqual(payload["ticket_id"], "tkt_0192")
        self.assertEqual(payload["rfp_id"], "rfp_0088")
        self.assertEqual(payload["status"], "analyzing")
        self.assertEqual(payload["location"], "Medellín")
        self.assertEqual(payload["client_name"], "Andes Tech Solutions")
        self.assertEqual(payload["service_type"], "recurring_catering")
        self.assertIn("created_at", payload)

    def test_no_duplicates(self):
        journal = rfp_events.Journal()
        ticket = make_ticket()

        journal.publish(ticket, META)
        journal.publish(ticket, META)

        self.assertEqual(len(journal.events), 1)

    def test_discarded_ticket(self):
        journal = rfp_events.Journal()
        ticket = make_ticket()

        ticket.status = "discarded"

        journal.publish(ticket, META)

        self.assertEqual(len(journal.events), 0)

    async def test_endpoint_sse(self):
        def identity(authorization: str = Header("")):
            if authorization != "Bearer sample":
                raise HTTPException(401)
            return "7", False, time() + 60

        app = FastAPI()
        rfp_events.register(app, identity)

        journal = rfp_events.Journal()
        ticket = make_ticket()

        journal.publish(ticket, META)

        scope = {
            "type": "http",
            "method": "GET",
            "path": "/events",
            "query_string": b"",
            "headers": [],
            "asgi": {"spec_version": "2.3"},
        }

        messages = []
        end = asyncio.Event()

        async def receive():
            await end.wait()
            return {"type": "http.disconnect"}

        async def send(message):
            messages.append(message)

            if b"event: rfp_ticket_created" in message.get("body", b""):
                end.set()

        await asyncio.wait_for(app(scope, receive, send), 2)

        self.assertEqual(messages[0]["status"], 401)

        messages.clear()

        scope["headers"] = [
            (b"authorization", b"Bearer sample"),
            (b"last-event-id", journal.origin.encode()),
        ]

        with patch.object(rfp_events, "journal", journal):
            await asyncio.wait_for(app(scope, receive, send), 2)

        self.assertEqual(messages[0]["status"], 200)

        headers = dict(messages[0]["headers"])

        self.assertTrue(
            headers[b"content-type"].startswith(b"text/event-stream")
        )

        self.assertEqual(headers[b"x-accel-buffering"], b"no")

        frame = messages[2]["body"].decode()

        self.assertIn("event: rfp_ticket_created", frame)
        self.assertIn("data: ", frame)
        self.assertTrue(frame.endswith("\n\n"))

        payload = json.loads(frame.split("data: ")[1])

        self.assertEqual(payload["ticket_id"], "tkt_0192")
        self.assertEqual(payload["status"], "analyzing")
        self.assertEqual(payload["client_name"], "Andes Tech Solutions")

        self.assertEqual(
            set(payload),
            {
                "ticket_id", "rfp_id", "client_name",
                "location", "service_type", "status", "created_at"
            },
        )

        self.assertFalse(journal.listeners)

    async def test_replay_after_disconnect(self):
        journal = rfp_events.Journal()

        journal.publish(make_ticket("ticket_1"), META)

        cursor = journal.events[-1][0]

        journal.publish(make_ticket("ticket_2"), META)

        stream = journal.stream(
            "7", False, cursor, time() + 0.05
        )

        output = "".join([frame async for frame in stream])

        self.assertIn("ticket_2", output)
        self.assertNotIn("ticket_1", output)

    async def test_user_isolation(self):
        journal = rfp_events.Journal()

        journal.publish(make_ticket(), META)

        stream = journal.stream(
            "99", False, journal.origin, time() + 0.05
        )

        output = "".join([frame async for frame in stream])

        self.assertNotIn("rfp_ticket_created", output)

    async def test_marketing_access(self):
        journal = rfp_events.Journal()

        journal.publish(make_ticket(), META)

        stream = journal.stream(
            "99", True, journal.origin, time() + 0.05
        )

        output = "".join([frame async for frame in stream])

        self.assertIn("rfp_ticket_created", output)

    async def test_keep_alive(self):
        journal = rfp_events.Journal()

        stream = journal.stream(
            "7", False, None, time() + 0.05
        )

        output = "".join([frame async for frame in stream])

        self.assertIn(": keep-alive", output)

    async def test_replay_gap(self):
        journal = rfp_events.Journal(capacity=1)

        cursor = journal.origin

        journal.publish(make_ticket("first"), META)
        journal.publish(make_ticket("second"), META)

        stream = journal.stream(
            "7", False, cursor, time() + 0.05
        )

        output = "".join([frame async for frame in stream])

        self.assertIn("replay_gap", output)
        self.assertIn("second", output)


def test_backoffice_without_jwt():
    from fastapi.testclient import TestClient
    from services.routers.rfp import router

    app = FastAPI()
    app.include_router(router)

    client = TestClient(app)

    response = client.get("/api/rfps/events")

    assert response.status_code == 401


def test_backoffice_invalid_jwt():
    from fastapi.testclient import TestClient
    from services.routers.rfp import router

    app = FastAPI()
    app.include_router(router)

    client = TestClient(app)

    with patch.dict("os.environ", {"JWT_SECRET_KEY": "test-only-secret"}):
        response = client.get(
            "/api/rfps/events",
            headers={"Authorization": "Bearer invalid-token"},
        )

    assert response.status_code == 401
