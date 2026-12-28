"""Distribución de eventos WebSocket por sesión en Brasaland."""

import asyncio
from collections import defaultdict
from contextlib import asynccontextmanager

from services.agent.chat_contract import server_events


class ChatBroker:

    def __init__(self):
        self._subscribers = defaultdict(set)

    @asynccontextmanager
    async def subscribe(self, session_id: str):
        queue = asyncio.Queue(maxsize=256)
        self._subscribers[session_id].add(queue)

        try:
            yield queue
        finally:
            subscribers = self._subscribers.get(session_id)
            if subscribers is not None:
                subscribers.discard(queue)
                if not subscribers:
                    self._subscribers.pop(session_id, None)

    async def publish(self, session_id: str, event: dict):
        validated = server_events.validate_python(event)

        if validated.data.session_id != session_id:
            raise ValueError("La sesión del evento no coincide")

        payload = validated.model_dump(mode="json")

        for queue in tuple(self._subscribers.get(session_id, ())):
            if queue.full():
                self._subscribers[session_id].discard(queue)
                while not queue.empty():
                    queue.get_nowait()
                queue.put_nowait(None)
                continue

            queue.put_nowait(payload)

    def subscribers_count(self, session_id: str):
        return len(self._subscribers.get(session_id, ()))


broker = ChatBroker()
