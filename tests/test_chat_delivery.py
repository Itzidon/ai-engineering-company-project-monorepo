import asyncio
import unittest

from services.agent.chat_broker import broker
from services.agent.chat_contract import client_events
from services.agent.chat_generation import GenerationManager
from services.agent.chat_numbers import validated_chunk
from services.agent.chat_sessions import ChatSessionStore


class DeliveryTests(unittest.IsolatedAsyncioTestCase):

    def test_fragmented_number(self):
        allowed = {"12,50"}

        ready, tail = validated_chunk(
            "", "Precio 12,", allowed
        )

        self.assertEqual((ready, tail), ("Precio ", "12,"))

        self.assertEqual(
            validated_chunk(tail, "50 EUR", allowed),
            ("12,50 EUR", ""),
        )

        self.assertIsNone(
            validated_chunk(tail, "60 EUR", allowed)
        )

        self.assertIsNone(
            validated_chunk("12", "", allowed, final=True)
        )

    async def test_one_generation_two_subscribers(self):
        calls = []

        async def source(chat, text, token):
            calls.append(text)
            yield "Primer "
            await asyncio.sleep(0)
            yield "turno"

        chat = ChatSessionStore().create("44", "miami")
        sid = chat.session.session_id
        manager = GenerationManager(source)

        event = client_events.validate_python({
            "event": "user_message",
            "data": {
                "session_id": sid,
                "text": "Hola",
            },
        })

        async with (
            broker.subscribe(sid) as a,
            broker.subscribe(sid) as b,
        ):
            await manager.handle(chat, event, "test")
            await asyncio.wait_for(manager.tasks[sid], 2)

            events = [
                a.get_nowait() for _ in range(a.qsize())
            ]

            self.assertEqual(
                events,
                [b.get_nowait() for _ in range(b.qsize())],
            )

            self.assertEqual(
                [x["event"] for x in events],
                [
                    "session_snapshot",
                    "token_chunk",
                    "token_chunk",
                    "generation_completed",
                ],
            )

            self.assertEqual(calls, ["Hola"])

        self.assertEqual(broker.subscribers_count(sid), 0)

    async def test_failure_retains_partial_without_user_abort(self):

        async def source(chat, text, token):
            yield "Parcial"
            raise TimeoutError("test")

        chat = ChatSessionStore().create("44", "miami")
        sid = chat.session.session_id
        manager = GenerationManager(source)

        message = chat.add_message(
            "assistant", "", "streaming"
        )

        async with broker.subscribe(sid) as queue:
            with self.assertLogs(
                "services.agent.chat_generation",
                level="ERROR",
            ):
                await manager.generate(
                    chat, message, "hola", "test"
                )

            self.assertEqual(
                queue.get_nowait()["event"],
                "token_chunk",
            )

            result = queue.get_nowait()

            self.assertEqual(
                result["event"],
                "session_snapshot",
            )

            self.assertEqual(
                result["data"]["messages"][-1]["status"],
                "failed",
            )

            self.assertEqual(message.content, "Parcial")
            self.assertTrue(queue.empty())
