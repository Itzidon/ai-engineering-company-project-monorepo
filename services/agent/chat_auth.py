"""Autenticación del chat WebSocket de Brasaland."""

import asyncio
from dataclasses import dataclass
from time import time

from fastapi import HTTPException, WebSocket
from jose import JWTError, jwt

from services.api.auth.security import get_current_user


@dataclass(frozen=True)
class ChatIdentity:
    user_id: str
    expires_at: float


def validate_chat_token(token: str) -> ChatIdentity:
    if not isinstance(token, str) or not token.strip():
        raise HTTPException(401, "Token obligatorio")

    user = get_current_user(token=token)

    try:
        claims = jwt.get_unverified_claims(token)
        expires_at = int(claims["exp"])
    except (JWTError, KeyError, ValueError, TypeError):
        raise HTTPException(401, "Token inválido") from None

    if expires_at <= time():
        raise HTTPException(401, "Token expirado")

    return ChatIdentity(
        user_id=str(user["id"]),
        expires_at=expires_at,
    )


async def authenticate_chat(websocket: WebSocket):
    await websocket.accept()

    try:
        frame = await asyncio.wait_for(
            websocket.receive_json(),
            timeout=10,
        )

        if not isinstance(frame, dict):
            raise ValueError("Formato incorrecto")

        if frame.get("event") != "auth":
            raise ValueError("Autenticación obligatoria")

        data = frame.get("data")

        if not isinstance(data, dict):
            raise ValueError("Datos incorrectos")

        token = data.get("token")

        identity = await asyncio.to_thread(
            validate_chat_token, token
        )

        return identity, token

    except (HTTPException, ValueError, asyncio.TimeoutError):
        await websocket.close(
            code=1008,
            reason="Autenticación requerida",
        )
        return None
