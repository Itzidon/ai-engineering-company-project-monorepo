"""Keep request counters independent across endpoint tests."""
import pytest
from services.ai_rate_limit import agent_limiter


@pytest.fixture(autouse=True)
def reset_ai_requests():
    with agent_limiter.lock:
        agent_limiter.requests.clear()
    yield
    with agent_limiter.lock:
        agent_limiter.requests.clear()
