import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from services.agent import routes
from services.api.auth import security
from services.agent.memory import evaluator
from services.agent.memory.store import MemoryStore


MESSAGE = (
    "El proveedor de vegetales de Medellin "
    "entrega los miercoles."
)


@pytest.fixture
def environment(tmp_path, monkeypatch):
    store = MemoryStore(tmp_path / "memory.sqlite")

    monkeypatch.setenv(
        "JWT_SECRET_KEY",
        "memory-test-key-not-for-production"
    )

    users = {
        1: {"id": 1, "role": "manager", "is_active": True},
        2: {"id": 2, "role": "manager", "is_active": True},
        3: {"id": 3, "role": "user", "is_active": True},
        4: {"id": 4, "role": "manager", "is_active": False},
    }

    monkeypatch.setattr(
        security.storage,
        "get_user_by_id",
        lambda uid: users.get(uid)
    )

    monkeypatch.setattr(
        routes, "MemoryStore", lambda **kwargs: MemoryStore(store.path, **kwargs)
    )

    monkeypatch.setattr(
        routes, "run_agent",
        lambda question: {
            "run_id": "test",
            "status": "completed",
            "answer": "Consulta recibida."
        }
    )

    def fake_llm(prompt, payload):
        message = payload["message"]

        if "proposal" in payload:
            return {
                "decision": (
                    "approved" if message == "Si, guardalo"
                    else "rejected"
                ),
                "confidence": "high",
                "edited_text": "",
                "remaining_question": "",
            }

        if message != MESSAGE:
            return {"propuesta_memoria": None}

        return {
            "propuesta_memoria": {
                "category": "supplier_delivery",
                "location": "Medellin",
                "subject": "vegetales",
                "value": "miercoles",
                "reason": "Correccion recurrente",
                "evidence": MESSAGE,
                "recurring": True,
                "confidence": "high",
            }
        }

    monkeypatch.setattr(
        evaluator, "request_json", fake_llm
    )

    app = FastAPI()
    app.include_router(routes.router)

    tokens = {
        uid: security.create_access_token(uid)
        for uid in users
    }

    return TestClient(app), store, tokens


def query(client, token=None, question=MESSAGE):
    headers = {}

    if token:
        headers["Authorization"] = f"Bearer {token}"

    return client.post(
        "/agent/query",
        headers=headers,
        json={
            "question": question,
            "memory_enabled": True,
            "language": "es",
            "conversation_id": "test-chat"
        }
    )


def test_missing_token(environment):
    client, _, _ = environment
    assert query(client).status_code == 401


def test_invalid_token(environment):
    client, _, _ = environment
    assert query(client, "invalid").status_code == 401


def test_forbidden_role(environment):
    client, _, tokens = environment
    assert query(client, tokens[3]).status_code == 403


def test_inactive_user(environment):
    client, _, tokens = environment
    assert query(client, tokens[4]).status_code == 401


def test_approved_cycle(environment):
    client, store, tokens = environment

    response = query(client, tokens[1])

    assert response.status_code == 200
    assert "recuerde" in response.json()["answer"]
    assert store.read("manager:1") == []

    response = query(
        client, tokens[1], "Si, guardalo"
    )

    assert response.status_code == 200
    assert len(store.read("manager:1")) == 1

    response = query(
        client, tokens[1],
        "Cuando entrega vegetales el proveedor de Medellin?"
    )

    assert response.status_code == 200
    assert "miercoles" in response.json()["answer"]


def test_rejected_cycle(environment):
    client, store, tokens = environment

    assert query(client, tokens[1]).status_code == 200

    response = query(
        client, tokens[1], "No lo guardes"
    )

    assert response.status_code == 200
    assert store.read("manager:1") == []

    assert store.audit_history("manager:1")[-1][
        "decision"
    ] == "rejected"


def test_user_isolation(environment):
    client, store, tokens = environment

    query(client, tokens[1])
    query(client, tokens[1], "Si, guardalo")

    response = query(
        client, tokens[2],
        "Cuando entrega vegetales el proveedor de Medellin?"
    )

    assert response.status_code == 200
    assert "miercoles" not in response.json()["answer"]
    assert store.read("manager:2") == []


def test_previous_agent_compatibility(environment):
    client, _, _ = environment

    response = client.post(
        "/agent/query",
        json={"question": "Consulta el ticket 1"}
    )

    assert response.status_code == 200
