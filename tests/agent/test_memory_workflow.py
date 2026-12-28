from services.agent.memory.store import MemoryStore
from services.agent.memory.workflow import (
    before_turn, after_turn
)

OWNER = "manager-demo"
MESSAGE = (
    "El proveedor de vegetales de Medellin "
    "entrega los miercoles."
)


def proposal_llm(*args):
    return {
        "propuesta_memoria": {
            "category": "supplier_delivery",
            "location": "Medellin",
            "subject": "vegetales",
            "value": "miercoles",
            "reason": "Correccion recurrente",
            "evidence": MESSAGE,
            "recurring": True,
            "confidence": "high",
        }
    }


def decision_llm(decision, remaining=""):
    def fake(*args):
        return {
            "decision": decision,
            "confidence": "high",
            "edited_text": "",
            "remaining_question": remaining,
        }
    return fake


def prepare(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")
    answer = after_turn(
        store, OWNER, MESSAGE,
        "Entendido.", llm=proposal_llm
    )
    return store, answer


def test_proposal_without_write(tmp_path):
    store, answer = prepare(tmp_path)
    assert "recuerde" in answer
    assert store.get_pending(OWNER)
    assert store.read(OWNER) == []


def test_approval(tmp_path):
    store, _ = prepare(tmp_path)
    result = before_turn(
        store, OWNER, "Si, guardalo",
        llm=decision_llm("approved")
    )
    assert result["decision"] == "approved"
    assert store.read(OWNER)[0]["value"] == "miercoles"
    assert store.get_pending(OWNER) is None


def test_rejection(tmp_path):
    store, _ = prepare(tmp_path)
    before_turn(
        store, OWNER, "No lo guardes",
        llm=decision_llm("rejected")
    )
    assert store.read(OWNER) == []
    assert store.get_pending(OWNER) is None
    assert store.audit_history(OWNER)[-1][
        "decision"
    ] == "rejected"


def test_ambiguous_decision(tmp_path):
    store, _ = prepare(tmp_path)
    result = before_turn(
        store, OWNER, "Quizas",
        llm=decision_llm("approved")
    )
    assert result["decision"] == "discarded"
    assert store.read(OWNER) == []


def test_change_topic(tmp_path):
    store, _ = prepare(tmp_path)
    result = before_turn(
        store, OWNER, "Consulta el ticket 1",
        llm=decision_llm("discarded")
    )
    assert result["question"] == "Consulta el ticket 1"
    assert store.read(OWNER) == []


def test_approval_and_followup(tmp_path):
    store, _ = prepare(tmp_path)
    result = before_turn(
        store, OWNER,
        "Si, guardalo. Consulta el ticket 1",
        llm=decision_llm(
            "approved", "Consulta el ticket 1"
        )
    )
    assert result["decision"] == "approved"
    assert result["question"] == "Consulta el ticket 1"
    assert len(store.read(OWNER)) == 1


def test_english_approval(tmp_path):
    store, _ = prepare(tmp_path)
    result = before_turn(
        store, OWNER, "Yes, remember it",
        language="en",
        llm=decision_llm("approved")
    )
    assert result["decision"] == "approved"
    assert len(store.read(OWNER)) == 1


def test_duplicate_pending(tmp_path):
    store, _ = prepare(tmp_path)
    original = store.get_pending(OWNER)
    after_turn(
        store, OWNER, MESSAGE,
        "Entendido", llm=proposal_llm
    )
    assert store.get_pending(OWNER) == original
