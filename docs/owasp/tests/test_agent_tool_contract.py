from unittest.mock import AsyncMock, patch

import pytest

from services.agent.ticket_nodes import ticket_node


@pytest.mark.parametrize("ticket_id", [1, 25, 100])
def test_ticket_tool_contract(ticket_id, monkeypatch):

    monkeypatch.setenv(
        "MCP_AGENT_TOKEN",
        "synthetic-test-token"
    )

    with patch(
        "services.agent.ticket_nodes.invoke_mcp_tool",
        new_callable=AsyncMock,
        return_value={
            "id": ticket_id, "status": "open", "category": "supply_issue",
            "origin": "branch", "branch": "central",
            "created_at": "2026-07-01T10:00:00+00:00",
            "updated_at": "2026-07-01T10:00:00+00:00",
        }
    ) as mock_tool:

        result = ticket_node({
            "question": f"Estado del ticket {ticket_id}"
        })

        mock_tool.assert_awaited_once_with(
            "get_incident",
            {"ticket_id": ticket_id},
            "synthetic-test-token"
        )

        assert result["ticket_result"]["status"] == "ok"
