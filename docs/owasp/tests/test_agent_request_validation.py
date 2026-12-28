from unittest.mock import patch, AsyncMock

import pytest

from services.agent.ticket_nodes import ticket_node


@pytest.mark.parametrize("question", [
    "Estado del ticket",
    "Consultar incidencia",
    "Estado del ticket 0",
    "",
])
def test_invalid_ticket_does_not_invoke_mcp(question):
    with patch(
        "services.agent.ticket_nodes.invoke_mcp_tool",
        new_callable=AsyncMock,
    ) as mocked_mcp:

        result = ticket_node({"question": question})

        mocked_mcp.assert_not_awaited()

        assert result["ticket_result"]["status"] == "invalid_id"
