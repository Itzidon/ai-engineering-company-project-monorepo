import pytest
from unittest.mock import patch

from services.agent.mcp_client import create_mcp_client


def test_missing_token_rejected():
    with pytest.raises(PermissionError):
        create_mcp_client(None)


def test_empty_token_rejected():
    with pytest.raises(PermissionError):
        create_mcp_client("")


def test_default_mcp_destination(monkeypatch):
    monkeypatch.delenv("BRASALAND_MCP_URL", raising=False)
    monkeypatch.delenv("MCP_URL", raising=False)

    with patch(
        "services.agent.mcp_client.MultiServerMCPClient"
    ) as client:
        create_mcp_client("synthetic-test-token")
        config = client.call_args.args[0]["brasaland"]

        assert config["url"] == "http://127.0.0.1:8001/mcp/"
        assert config["transport"] == "streamable_http"


def test_configured_mcp_destination(monkeypatch):
    expected = "https://mcp.example.test/mcp/"
    monkeypatch.setenv("BRASALAND_MCP_URL", expected)

    with patch(
        "services.agent.mcp_client.MultiServerMCPClient"
    ) as client:
        create_mcp_client("synthetic-test-token")
        config = client.call_args.args[0]["brasaland"]

        assert config["url"] == expected
