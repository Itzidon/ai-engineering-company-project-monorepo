import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

class TestMCPPermissions(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        config = json.loads(
            (ROOT / "infra/mcp/brasaland-realm.json").read_text()
        )
        cls.clients = {
            c["clientId"]: c for c in config["clients"]
        }

    def check_permissions(self, name, expected):
        client = self.clients[name]
        self.assertEqual(
            set(client["optionalClientScopes"]),
            set(expected)
        )
        self.assertEqual(client["defaultClientScopes"], [])
        self.assertFalse(client["fullScopeAllowed"])

    def test_agent_read_only(self):
        self.check_permissions(
            "brasaland-agent",
            ["incidents:read", "inventory:read"]
        )

    def test_ticket_manager(self):
        self.check_permissions(
            "brasaland-ticket-manager",
            ["incidents:read", "incidents:write"]
        )

    def test_inventory_viewer(self):
        self.check_permissions(
            "brasaland-inventory-viewer",
            ["inventory:read"]
        )

    def test_no_permissions(self):
        self.check_permissions(
            "brasaland-nobody", []
        )

if __name__ == "__main__":
    unittest.main(verbosity=2)
