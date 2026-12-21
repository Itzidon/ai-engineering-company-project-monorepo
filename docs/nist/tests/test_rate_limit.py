from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from services.agent import routes
from services.ai_rate_limit import AIRateLimiter


def test_rate_limit_and_recovery(monkeypatch):
    now = [0.0]

    limiter = AIRateLimiter(
        limit=20,
        window=60,
        clock=lambda: now[0]
    )

    monkeypatch.setattr(routes, "agent_limiter", limiter)

    app = FastAPI()
    app.include_router(routes.router)
    client = TestClient(app)

    with patch.object(routes, "run_agent") as agent:
        agent.return_value = {
            "run_id": "test-run",
            "answer": "Test answer",
            "status": "success",
        }

        for _ in range(20):
            response = client.post(
                "/agent/query",
                json={"question": "Inventario"}
            )
            assert response.status_code == 200

        blocked = client.post(
            "/agent/query",
            json={"question": "Inventario"}
        )

        assert blocked.status_code == 429
        assert blocked.headers["retry-after"] == "60"
        assert agent.call_count == 20

        now[0] = 60.0

        recovered = client.post(
            "/agent/query",
            json={"question": "Inventario"}
        )

        assert recovered.status_code == 200
        assert agent.call_count == 21
