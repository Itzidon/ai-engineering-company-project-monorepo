import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, MagicMock

from services.agent import tracing

question = "Cliente ficticio: demo@example.invalid"
answer = "Respuesta ficticia ABC123"

with TemporaryDirectory() as folder:
    with patch.object(tracing, "TRACE_DIR", Path(folder)), \
         patch.object(tracing, "agent_graph") as graph:

        graph.stream.return_value = [
            {"support": {"answer": answer}}
        ]

        state = MagicMock()
        state.values = {"answer": answer}
        graph.get_state.return_value = state

        result = tracing.run_agent(question)

        path = Path(folder) / (result["run_id"] + ".json")
        content = path.read_text()
        saved = json.loads(content)

        print("=== TRACE PRIVACY ASSESSMENT ===")
        print("Synthetic data only")
        print("Question stored:", question in content)
        print("Answer stored:", answer in content)
        print("Execution ID stored:", "run_id" in saved)
        print("Timestamp stored:", "timestamp" in saved)
        print("Status stored:", "status" in saved)

        if question in content or answer in content:
            print("REVIEW: Conversation content persisted")
        else:
            print("PASS: Conversation content excluded")
