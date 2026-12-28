"""These names represent business operations, not deployed MCP endpoints."""

import unittest

from services.agent.tool_policy import validate_tool_call


class SensitiveActionPolicyTests(unittest.TestCase):
    def assert_denied(self, name, arguments):
        with self.assertRaises(PermissionError):
            validate_tool_call(name, arguments)
        # A caller's flag must never grant the read-only agent write access.
        with self.assertRaises(PermissionError):
            validate_tool_call(name, {**arguments, "confirmed": True})

    def test_bulk_campaign(self):
        self.assert_denied("send_mass_campaign", {"campaign_id": 1})

    def test_supplier_order(self):
        self.assert_denied("place_supplier_order", {"supplier_id": 1})

    def test_points_adjustment(self):
        self.assert_denied("adjust_points", {"customer_id": 1, "delta": 5})

    def test_points_cancellation(self):
        self.assert_denied("cancel_points", {"transaction_id": 1})

    def test_supplier_status(self):
        self.assert_denied("change_supplier_status", {"supplier_id": 1, "status": "suspended"})

    def test_existing_read_operations(self):
        for name, args in (("get_inventory", {"product": "Sal"}), ("get_incident", {"ticket_id": 1})):
            with self.subTest(name=name):
                self.assertEqual(validate_tool_call(name, args), args)
