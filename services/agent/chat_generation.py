"""Control de generaciones interrumpibles de Brasaland."""

import asyncio
import logging
from contextlib import aclosing

from services.agent.chat_broker import broker

logger = logging.getLogger(__name__)


class GenerationManager:

    def __init__(self, stream_factory):
        self.stream_factory = stream_factory
        self.tasks = {}
        self.locks = {}

    async def emit(self, sid, event, **data):
        await broker.publish(sid, {
            "event": event,
            "data": {
                "session_id": sid,
                **data,
            },
        })

    async def generate(self, chat, message, text, token):
        sid = chat.session.session_id
        sequence = 0

        try:
            stream = self.stream_factory(chat, text, token)

            async with aclosing(stream):
                async for chunk in stream:
                    if not chunk:
                        continue

                    message.content += chunk

                    await self.emit(
                        sid,
                        "token_chunk",
                        token=chunk,
                        sequence=sequence,
                    )

                    sequence += 1

            message.status = "completed"

            await self.emit(
                sid,
                "generation_completed",
                message_id=message.message_id,
            )

        except asyncio.CancelledError:
            message.status = "interrupted"
            chat.session.status = "interrupted"

            await self.emit(
                sid,
                "generation_interrupted",
                message_id=message.message_id,
                status="interrupted",
            )
            raise

        except Exception:
            logger.exception("Error durante la generación")
            message.status = "interrupted"
            chat.session.status = "interrupted"

            await self.emit(
                sid,
                "generation_interrupted",
                message_id=message.message_id,
                status="interrupted",
            )

        finally:
            if self.tasks.get(sid) is asyncio.current_task():
                self.tasks.pop(sid, None)

    async def handle(self, chat, event, token):
        sid = chat.session.session_id

        if event.data.session_id != sid:
            raise ValueError("Sesión incorrecta")

        lock = self.locks.setdefault(sid, asyncio.Lock())

        async with lock:
            previous = self.tasks.get(sid)

            if previous and not previous.done():
                previous.cancel()
                await asyncio.gather(
                    previous,
                    return_exceptions=True,
                )

                if chat.messages[-1].status == "streaming":
                    partial = chat.messages[-1]
                    partial.status = "interrupted"
                    chat.session.status = "interrupted"

                    await self.emit(
                        sid,
                        "generation_interrupted",
                        message_id=partial.message_id,
                        status="interrupted",
                    )

            if event.event == "interrupt_requested":
                text = event.data.new_input.strip()
            else:
                text = event.data.text.strip()

            if not text:
                return

            chat.session.status = "active"
            chat.add_message("user", text)

            message = chat.add_message(
                "assistant",
                "",
                "streaming",
            )

            await broker.publish(sid, chat.snapshot())

            self.tasks[sid] = asyncio.create_task(
                self.generate(chat, message, text, token)
            )
