import importlib
import pytest
from data.pipelines.rfp_intake import model_agents as ai
from data.pipelines.rfp_intake.graph import graph


@pytest.fixture
def model(monkeypatch):
    monkeypatch.setenv("RFP_MODE", "openai")
    module = importlib.import_module("data.pipelines.rfp_intake.graph")
    monkeypatch.setattr(
        module,
        "convert",
        lambda path: (
            "Cliente: Azul\nPropuesta de catering semanal\nMenú estándar para 220 personas\nLínea privada"
        ),
    )
    return monkeypatch


def test_parallel_roles_and_handoff(model):
    calls = []

    def fake(role, instruction, payload, schema):
        calls.append(role)
        if role == "classifier":
            return schema(valid=True, reason="Petición comercial")
        if role == "orchestrator":
            return schema(
                service="catering semanal",
                assignments=[
                    {"department": d, "lines": [1 if d == "marketing" else 2]}
                    for d in ("marketing", "operaciones", "procurement")
                ],
            )
        if role == "synthesizer":
            assert len(payload["sections"]) == 3
            return schema(overview="Coordinar catering", conflicts=["Verificar fechas"])
        assert "Línea privada" not in str(payload)
        assert "scope" not in payload["metadata"]
        assert list(payload["extracts"]) == [0]
        return schema(action="Revisar " + role, evidence=[0], questions=["¿Qué días?"])

    model.setattr(ai, "ask", fake)
    h = graph.invoke({"path": "mock", "ticket_id": "demo"})["handoff"]
    assert calls[:2] == ["classifier", "orchestrator"] and calls[-1] == "synthesizer"
    assert sorted(calls[2:-1]) == ["marketing", "operaciones", "procurement"]
    assert h["ticket_id"] == "demo" and h["metadata"]["mode"] == "openai"
    assert h["conflicts"] == ["Verificar fechas"]
    item = h["workstreams"][2]
    assert item["contact"] == "Lucía Fernández"
    assert "budget_range" in item["key_aspects"]["open_questions"]
    assert "220" in item["key_aspects"]["evidence"][0]


def test_invalid_stops(model):
    def reject(role, *args):
        assert role == "classifier"
        return ai.Decision(valid=False, reason="Consulta de franquicias")

    model.setattr(ai, "ask", reject)
    r = graph.invoke({"path": "mock", "ticket_id": "demo"})
    assert not r["decision"]["valid"] and "handoff" not in r


def test_provider_failure_not_rejection(model):
    def fail(*args):
        raise TimeoutError

    model.setattr(ai, "ask", fail)
    with pytest.raises(TimeoutError):
        graph.invoke({"path": "mock", "ticket_id": "demo"})


@pytest.mark.parametrize("ids", [[], [-1], [1]])
def test_invalid_evidence(ids):
    with pytest.raises(ValueError):
        ai.select(["texto"], ids)


def test_no_generated_digits():
    with pytest.raises(ValueError):
        ai.prose("Cotizar 500 menús")


def test_unknown_department():
    with pytest.raises(ValueError):
        ai.Assignment(department="legal", lines=[0])
