import asyncio
import pytest
from unittest.mock import patch, AsyncMock

from services.agent.tool_policy import validate_tool_call
from services.agent import mcp_client


@pytest.mark.parametrize("name,args", [
    ("get_incident", {"ticket_id": 1}),
    ("get_inventory", {"product": "Chimichurri"}),
])
def test_approved_tools(name, args):
    assert validate_tool_call(name, args) == args


@pytest.mark.parametrize("name,args", [
    ("get_incident", {"ticket_id": -1}),
    ("get_incident", {"ticket_id": True}),
    ("get_incident", {"ticket_id": "1"}),
    ("get_incident", {}),
    ("get_inventory", {"product": ""}),
    ("get_inventory", {"product": "a" * 121}),
    ("get_inventory", {"product": None}),
    ("get_inventory", {"product": "Test", "extra": 1}),
])
def test_invalid_arguments(name, args):
    with pytest.raises(ValueError):
        validate_tool_call(name, args)


@pytest.mark.parametrize("name", [
    "delete_incident",
    "approve_order",
    "adjust_points",
    "change_supplier_status",
])
def test_unauthorized_tool_blocked(name):
    with patch.object(mcp_client, "create_mcp_client") as client:
        with pytest.raises(PermissionError):
            asyncio.run(
                mcp_client.invoke_mcp_tool(name, {}, "test-token")
            )
        client.assert_not_called()


def test_valid_tool_execution():
    tool = AsyncMock()
    tool.name = "get_incident"
    tool.ainvoke.return_value = {"status": "ok"}

    with patch.object(mcp_client, "create_mcp_client") as client:
        client.return_value.get_tools = AsyncMock(return_value=[tool])

        result = asyncio.run(
            mcp_client.invoke_mcp_tool(
                "get_incident",
                {"ticket_id": 1},
                "test-token",
            )
        )

        assert result == {"status": "ok"}
        tool.ainvoke.assert_awaited_once_with({"ticket_id": 1})
