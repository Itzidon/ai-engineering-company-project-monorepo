import unittest
from pydantic import ValidationError
from services.agent.routes import AgentRequest

class TestAgentValidation(unittest.TestCase):

    def test_valid_question(self):
        question = "¿Cuánto inventario queda?"
        request = AgentRequest(question=question)
        self.assertEqual(request.question, question)

    def test_empty_question(self):
        with self.assertRaises(ValidationError):
            AgentRequest(question="")

    def test_whitespace_question(self):
        with self.assertRaises(ValidationError):
            AgentRequest(question="   ")

    def test_maximum_length(self):
        request = AgentRequest(question="A" * 2000)
        self.assertEqual(len(request.question), 2000)

    def test_excessive_length(self):
        with self.assertRaises(ValidationError):
            AgentRequest(question="A" * 2001)

    def test_missing_question(self):
        with self.assertRaises(ValidationError):
            AgentRequest()

if __name__ == "__main__":
    unittest.main(verbosity=2)
