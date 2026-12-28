import pytest
from unittest.mock import patch
from fastapi import FastAPI
from fastapi.testclient import TestClient

from services.agent import routes
from services.routers import knowledge

app = FastAPI()
app.include_router(routes.router)
app.include_router(knowledge.router)
client = TestClient(app)

ENDPOINTS = [
    "/agent/query",
    "/knowledge/query",
]


@pytest.mark.parametrize("endpoint", ENDPOINTS)
@pytest.mark.parametrize("payload", [
    {},
    {"question": ""},
    {"question": "     "},
    {"question": None},
    {"question": 123},
    {"question": ["invalid"]},
    {"question": "a" * 2001},
    {"question": "Hello\x00World"},
])
def test_invalid_input(endpoint, payload):
    with patch.object(routes, "run_agent") as agent, \
         patch.object(knowledge, "query") as rag:

        response = client.post(endpoint, json=payload)

        assert response.status_code == 422
        agent.assert_not_called()
        rag.assert_not_called()


@pytest.mark.parametrize("endpoint", ENDPOINTS)
@pytest.mark.parametrize("question, expected", [
    ("Hola", "Hola"),
    ("  Inventario  ", "Inventario"),
    ("a" * 2000, "a" * 2000),
    ("Cafe\u0301", "Café"),
])
def test_valid_input(endpoint, question, expected):
    with patch.object(routes, "run_agent") as agent, \
         patch.object(knowledge, "query") as rag:

        agent.return_value = {
            "run_id": "test-run",
            "answer": "Test answer",
            "status": "success",
        }
        rag.return_value = "Test answer"

        response = client.post(
            endpoint,
            json={"question": question}
        )

        assert response.status_code == 200

        if endpoint == "/agent/query":
            assert routes.AgentRequest(question=question).question == expected
            if expected == "Inventario":
                agent.assert_called_once_with(expected)
            else:
                agent.assert_not_called()
            rag.assert_not_called()
        else:
            rag.assert_called_once_with(expected)
            agent.assert_not_called()
