import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

class TestBuildProtection(unittest.TestCase):

    def setUp(self):
        self.rules = (
            ROOT / ".dockerignore"
        ).read_text().splitlines()

        self.mcp_rules = (
            ROOT / "mcps/Dockerfile.dockerignore"
        ).read_text().splitlines()

    def test_environment_file_exclusion(self):
        self.assertIn(".env", self.rules)

    def test_environment_variants(self):
        self.assertIn(".env.*", self.rules)

    def test_nested_environment_files(self):
        self.assertIn("**/.env", self.rules)
        self.assertIn("**/.env.*", self.rules)

    def test_git_metadata_exclusion(self):
        self.assertIn(".git", self.rules)

    def test_mcp_default_exclusion(self):
        self.assertEqual(self.mcp_rules[0], "**")

if __name__ == "__main__":
    unittest.main(verbosity=2)
