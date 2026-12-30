import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, MagicMock

from services.agent import tracing


class TestTracePrivacy(unittest.TestCase):

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

        directory = patch.object(
            tracing, "TRACE_DIR", self.folder
        )
        directory.start()
        self.addCleanup(directory.stop)

        graph = patch.object(tracing, "agent_graph")
        self.graph = graph.start()
        self.addCleanup(graph.stop)

        self.question = "Estado del ticket 3456"
        self.answer = "Synthetic answer ABC123"

        self.graph.stream.return_value = [
            {"support": {"answer": self.answer}}
        ]

        state = MagicMock()
        state.values = {"answer": self.answer}
        self.graph.get_state.return_value = state

    def read_trace(self):
        files = list(self.folder.glob("*.json"))
        self.assertEqual(len(files), 1)
        return files[0].read_text()

    def test_personal_data_stops_before_graph(self):
        result = tracing.run_agent("demo@example.invalid")
        self.graph.stream.assert_not_called()
        self.assertTrue(result["guardrail_blocked"])
        for path in self.folder.glob("*.json"):
            self.assertNotIn("demo@example.invalid", path.read_text())

    def test_question_not_stored(self):
        tracing.run_agent(self.question)
        self.assertNotIn(self.question, self.read_trace())

    def test_answer_not_stored(self):
        tracing.run_agent(self.question)
        self.assertNotIn(self.answer, self.read_trace())

    def test_response_preserved(self):
        result = tracing.run_agent(self.question)
        self.assertEqual(result["answer"], self.answer)

    def test_metadata_preserved(self):
        tracing.run_agent(self.question)
        saved = json.loads(self.read_trace())

        for key in ["run_id", "timestamp", "status",
                    "total_duration_ms", "step_count"]:
            self.assertIn(key, saved)

    def test_error_privacy(self):
        self.graph.stream.side_effect = ValueError(
            "private-error-example"
        )

        with self.assertRaises(ValueError):
            tracing.run_agent(self.question)

        content = self.read_trace()
        self.assertNotIn(self.question, content)
        self.assertNotIn("private-error-example", content)
        self.assertEqual(json.loads(content)["status"], "failed")


if __name__ == "__main__":
    unittest.main(verbosity=2)
