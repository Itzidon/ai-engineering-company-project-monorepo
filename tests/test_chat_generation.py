"""Pruebas de streaming y cancelación de Brasaland."""

import asyncio

from services.agent.chat_generation import GenerationManager
from services.agent.chat_contract import client_events
from services.agent.chat_sessions import ChatSessionStore
from services.agent.chat_broker import broker


def test_streaming_and_interruption():

    async def run():

        cancelled = asyncio.Event()
        started = asyncio.Event()

        async def test_stream(chat, text, token):
            if text == "Primera pregunta":
                try:
                    yield "La respuesta inicial"
                    started.set()
                    await asyncio.sleep(30)
                    yield "ESTO NO DEBE APARECER"
                finally:
                    cancelled.set()
            else:
                yield "Respuesta "
                yield "sobre Miami"

        store = ChatSessionStore()
        chat = store.create("44", "miami")
        sid = chat.session.session_id

        manager = GenerationManager(test_stream)

        async with broker.subscribe(sid) as queue:

            first = client_events.validate_python({
                "event": "user_message",
                "data": {
                    "session_id": sid,
                    "text": "Primera pregunta",
                },
            })

            await manager.handle(chat, first, "test")

            await asyncio.wait_for(started.wait(), 2)

            original_task = manager.tasks[sid]

            redirect = client_events.validate_python({
                "event": "interrupt_requested",
                "data": {
                    "session_id": sid,
                    "new_input": "Me refería a Miami",
                },
            })

            await manager.handle(chat, redirect, "test")

            await asyncio.wait_for(
                manager.tasks[sid],
                timeout=2,
            )

            assert cancelled.is_set()
            assert original_task.cancelled()

            assert len(chat.messages) == 4

            assert chat.messages[1].status == "interrupted"
            assert chat.messages[1].content == "La respuesta inicial"

            assert chat.messages[2].content == "Me refería a Miami"

            assert chat.messages[3].status == "completed"
            assert chat.messages[3].content == "Respuesta sobre Miami"

            events = []

            while not queue.empty():
                events.append(queue.get_nowait())

            names = [event["event"] for event in events]

            assert names.count("generation_interrupted") == 1
            assert names.count("generation_completed") == 1

            chunks = [
                event["data"]["token"]
                for event in events
                if event["event"] == "token_chunk"
            ]

            assert chunks == [
                "La respuesta inicial",
                "Respuesta ",
                "sobre Miami",
            ]

            assert sid not in manager.tasks

            print("✅ Generación original cancelada")
            print("✅ Mensaje parcial conservado")
            print("✅ Sin tokens adicionales del turno cancelado")
            print("✅ Nueva pregunta recibida")
            print("✅ Nueva respuesta independiente")
            print("✅ Generación final completada")

    asyncio.run(run())
