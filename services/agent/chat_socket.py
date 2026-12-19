"""WebSocket del agente de soporte de Brasaland."""

import asyncio
from services.agent.chat_stream import manager
import anyio
from time import time

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from services.agent.chat_auth import authenticate_chat
from services.agent.chat_broker import broker
from services.agent.chat_contract import client_events
from services.agent.chat_sessions import sessions


router = APIRouter()


@router.websocket("/ws/{session_id}")
async def chat_socket(websocket: WebSocket, session_id: str):

    try:
        authentication = await authenticate_chat(websocket)

        if authentication is None:
            return

        identity, token = authentication

        try:
            conversation = sessions.get(
                session_id,
                identity.user_id,
            )
        except PermissionError:
            await websocket.close(
                code=1008,
                reason="Acceso denegado",
            )
            return

        async with broker.subscribe(session_id) as queue:

            await websocket.send_json(
                conversation.snapshot()
            )

            async def sender():
                while True:
                    event = await queue.get()

                    if event is None:
                        return 1013

                    await websocket.send_json(event)

            async def receiver():
                while True:
                    try:
                        raw = await websocket.receive_json()
                        event = client_events.validate_python(raw)
                    except (ValidationError, ValueError):
                        return 1008

                    if event.data.session_id != session_id:
                        return 1008

                    handler = getattr(
                        websocket.app.state,
                        "chat_handler",
                        manager.handle,
                    )

                    if handler is None:
                        return 1013

                    await handler(
                        conversation,
                        event,
                        token,
                    )

            tasks = {
                asyncio.create_task(sender()),
                asyncio.create_task(receiver()),
            }

            try:
                done, _ = await asyncio.wait(
                    tasks,
                    timeout=max(0, identity.expires_at - time()),
                    return_when=asyncio.FIRST_COMPLETED,
                )

                code = 1008

                for task in done:
                    code = task.result()

                await websocket.close(code=code)

            finally:
                with anyio.CancelScope(shield=True):
                    for task in tasks:
                        task.cancel()

                    await asyncio.gather(
                        *tasks,
                        return_exceptions=True,
                    )

    except WebSocketDisconnect:
        return
