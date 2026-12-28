"""Pruebas WebSocket del agente de Brasaland."""

import secrets

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from services.agent.routes import router
from services.agent.chat_sessions import sessions
from services.api.auth import storage
from services.api.auth.security import create_access_token


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        secrets.token_hex(32),
    )

    monkeypatch.setattr(
        storage,
        "get_user_by_id",
        lambda uid: {"id": uid, "is_active": True},
    )

    app = FastAPI()
    app.include_router(router)

    with TestClient(app) as test_client:
        yield test_client


def authenticate(ws, user_id=44):
    ws.send_json({
        "event": "auth",
        "data": {
            "token": create_access_token(user_id)
        },
    })


def test_invalid_token(client):
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect(
            "/agent/ws/chat_0044"
        ) as ws:
            ws.send_json({
                "event": "auth",
                "data": {"token": "invalid"},
            })
            ws.receive_json()

    assert error.value.code == 1008


def test_missing_authentication(client):
    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect(
            "/agent/ws/chat_0044"
        ) as ws:
            ws.send_json({
                "event": "user_message",
                "data": {"text": "Hola"},
            })
            ws.receive_json()

    assert error.value.code == 1008


def test_valid_connection(client):
    chat = sessions.create("44", "miami")
    sid = chat.session.session_id

    with client.websocket_connect(
        f"/agent/ws/{sid}"
    ) as ws:
        authenticate(ws)
        result = ws.receive_json()

        assert result["event"] == "session_snapshot"
        assert result["data"]["session_id"] == sid
        assert result["data"]["messages"] == []


def test_user_isolation(client):
    chat = sessions.create("44", "miami")
    sid = chat.session.session_id

    with pytest.raises(WebSocketDisconnect) as error:
        with client.websocket_connect(
            f"/agent/ws/{sid}"
        ) as ws:
            authenticate(ws, 99)
            ws.receive_json()

    assert error.value.code == 1008


def test_reconnection_history(client):
    chat = sessions.create("44", "miami")
    sid = chat.session.session_id

    chat.add_message("user", "Consulta de inventario")
    chat.add_message(
        "assistant",
        "El inventario disponible...",
        "interrupted",
    )

    with client.websocket_connect(
        f"/agent/ws/{sid}"
    ) as ws:
        authenticate(ws)
        first = ws.receive_json()

    with client.websocket_connect(
        f"/agent/ws/{sid}"
    ) as ws:
        authenticate(ws)
        restored = ws.receive_json()

    assert restored == first
    assert len(restored["data"]["messages"]) == 2

    assert (
        restored["data"]["messages"][1]["status"]
        == "interrupted"
    )
