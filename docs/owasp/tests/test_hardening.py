import unittest
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[3]

class TestSecurityHardening(unittest.TestCase):

    def setUp(self):
        self.compose = yaml.safe_load(
            (ROOT / "docker-compose.yml").read_text()
        )
        self.services = self.compose["services"]

    def test_mcp_non_root(self):
        content = (ROOT / "mcps/Dockerfile").read_text()
        users = [
            line.strip() for line in content.splitlines()
            if line.strip().startswith("USER ")
        ]
        self.assertTrue(users)
        self.assertEqual(users[-1], "USER 10001:10001")

    def test_redis_no_published_ports(self):
        self.assertFalse(
            self.services["redis"].get("ports")
        )

    def test_redis_internal_network(self):
        self.assertIn(
            "brasaland",
            self.services["redis"]["networks"]
        )

    def test_backend_internal_redis(self):
        self.assertIn(
            "redis://redis:6379",
            self.services["backend"]["environment"]["REDIS_URL"]
        )

    def test_worker_internal_redis(self):
        self.assertIn(
            "redis://redis:6379",
            self.services["worker"]["environment"]["REDIS_URL"]
        )

    def test_hardening_report(self):
        report = ROOT / "docs/owasp/hardening/container-hardening.md"
        self.assertTrue(report.is_file())
        content = report.read_text()
        self.assertIn("MCP Least Privilege", content)
        self.assertIn("Redis Network Isolation", content)

    def test_evidence_files(self):
        evidence = ROOT / "docs/owasp/evidence"
        files = [
            "04-mcp-before.txt",
            "05-mcp-after.txt",
            "07-mcp-runtime-validation.txt",
            "08-mcp-service.txt",
            "09-mcp-authentication.txt",
            "10-redis-before.txt",
            "11-redis-after.txt",
        ]
        for name in files:
            path = evidence / name
            self.assertTrue(path.is_file(), name)
            self.assertGreater(path.stat().st_size, 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
