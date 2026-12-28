import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, MagicMock

from services.agent import tracing


class TestAgentLogging(unittest.TestCase):

    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)

        directory = patch.object(
            tracing, "TRACE_DIR", self.folder
        )
        directory.start()
        self.addCleanup(directory.stop)

        graph = patch.object(
            tracing, "agent_graph"
        )
        self.graph = graph.start()
        self.addCleanup(graph.stop)

        self.graph.stream.return_value = [
            {"support": {"status": "ok"}}
        ]

        state = MagicMock()
        state.values = {"answer": "Test response"}
        self.graph.get_state.return_value = state

    def execute_agent(self):
        return tracing.run_agent("Cuanto stock de arroz queda?")

    def test_execution_identifier(self):
        result = self.execute_agent()
        self.assertTrue(result["run_id"])

    def test_execution_timestamp(self):
        result = self.execute_agent()
        self.assertTrue(result["timestamp"])

    def test_execution_duration(self):
        result = self.execute_agent()
        self.assertGreaterEqual(
            result["total_duration_ms"], 0
        )

    def test_log_persistence(self):
        result = self.execute_agent()
        path = self.folder / (result["run_id"] + ".json")
        self.assertTrue(path.exists())
        saved = json.loads(path.read_text())
        self.assertEqual(saved["status"], "completed")

    def test_error_logging(self):
        self.graph.stream.side_effect = ValueError(
            "Synthetic error"
        )

        with self.assertRaises(ValueError):
            self.execute_agent()

        files = list(self.folder.glob("*.json"))
        self.assertEqual(len(files), 1)

        saved = json.loads(files[0].read_text())
        self.assertEqual(saved["status"], "failed")
        self.assertEqual(saved["error"], "ValueError")


if __name__ == "__main__":
    unittest.main(verbosity=2)
