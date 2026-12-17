from services.agent.memory.store import MemoryStore
from services.agent.memory.conversation import run_memory_turn
from services.agent.memory.workflow import before_turn, after_turn

OWNER = "manager-demo"
MESSAGE = (
    "El proveedor de vegetales de Medellin "
    "entrega los miercoles."
)

PROPOSAL = {
    "category": "supplier_delivery",
    "location": "Medellin",
    "subject": "vegetales",
    "value": "miercoles",
    "reason": "Correccion recurrente",
    "evidence": MESSAGE,
    "recurring": True,
    "confidence": "high",
}


def responder(question):
    return {
        "run_id": "demo",
        "status": "completed",
        "answer": "Consulta recibida."
    }


def proposal_llm(*args):
    return {"propuesta_memoria": PROPOSAL}


def no_proposal(*args):
    return {"propuesta_memoria": None}


def decision_llm(decision):
    def fake(*args):
        return {
            "decision": decision,
            "confidence": "high",
            "edited_text": "",
            "remaining_question": "",
        }
    return fake


def test_complete_approved_cycle(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")

    first = run_memory_turn(
        store, OWNER, MESSAGE, responder,
        llm=proposal_llm
    )

    assert "recuerde" in first["answer"]
    assert store.read(OWNER) == []

    run_memory_turn(
        store, OWNER, "Si, guardalo",
        responder, llm=decision_llm("approved")
    )

    future = run_memory_turn(
        MemoryStore(store.path),
        OWNER,
        "Cuando entrega vegetales el proveedor de Medellin?",
        responder,
        llm=no_proposal
    )

    assert "miercoles" in future["answer"]
    assert len(store.read(OWNER)) == 1
    print("CICLO APROBADO: recuerdo recuperado")


def test_complete_rejected_cycle(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")

    run_memory_turn(
        store, OWNER, MESSAGE, responder,
        llm=proposal_llm
    )

    run_memory_turn(
        store, OWNER, "No lo guardes",
        responder, llm=decision_llm("rejected")
    )

    future = run_memory_turn(
        store, OWNER,
        "Cuando entrega vegetales el proveedor de Medellin?",
        responder, llm=no_proposal
    )

    assert "miercoles" not in future["answer"]
    assert store.read(OWNER) == []
    print("CICLO RECHAZADO: memoria sin cambios")


def test_edit_requires_confirmation(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")

    after_turn(
        store, OWNER, MESSAGE,
        "Entendido", llm=proposal_llm
    )

    def edit_llm(prompt, payload):
        if "proposal" in payload:
            return {
                "decision": "edited",
                "confidence": "high",
                "edited_text": "jueves",
                "remaining_question": "",
            }

        return {
            "propuesta_memoria": dict(
                PROPOSAL,
                value="jueves",
                evidence="Mejor los jueves"
            )
        }

    result = before_turn(
        store, OWNER, "Mejor los jueves",
        llm=edit_llm
    )

    assert result["decision"] == "edited"
    assert store.read(OWNER) == []
    assert store.get_pending(OWNER)["value"] == "jueves"

    before_turn(
        store, OWNER, "Si, guardalo",
        llm=decision_llm("approved")
    )

    assert store.read(OWNER)[0]["value"] == "jueves"


def test_expired_memory(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")

    p = store.propose(
        OWNER, "medellin:vegetales",
        "miercoles", "Demo"
    )

    store.resolve(
        OWNER, p["proposal_id"], "approved"
    )

    with store.transaction() as db:
        db.execute(
            "UPDATE memories SET expires_at = 0"
        )

    store.cleanup()
    assert store.read(OWNER) == []


def test_expired_proposal(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")

    store.propose(
        OWNER, "medellin:vegetales",
        "miercoles", "Demo"
    )

    with store.transaction() as db:
        db.execute(
            "UPDATE pending SET expires_at = 0"
        )

    store.cleanup()
    assert store.get_pending(OWNER) is None
    assert store.read(OWNER) == []
    assert store.audit_history(OWNER)[-1]["decision"] == "expired"


def test_deduplication(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")

    p = store.propose(
        OWNER, "medellin:vegetales",
        "miercoles", "Demo"
    )

    store.resolve(
        OWNER, p["proposal_id"], "approved"
    )

    assert store.propose(
        OWNER, "medellin:vegetales",
        "miercoles", "Demo"
    ) is None

    assert len(store.read(OWNER)) == 1


def test_memory_limit(tmp_path):
    store = MemoryStore(
        tmp_path / "memory.sqlite",
        max_entries=2
    )

    for i in range(3):
        p = store.propose(
            OWNER, f"fact:{i}",
            f"value:{i}", "Demo"
        )
        store.resolve(
            OWNER, p["proposal_id"], "approved"
        )

    assert len(store.read(OWNER)) == 2


def test_user_isolation(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")

    p = store.propose(
        OWNER, "medellin:vegetales",
        "miercoles", "Demo"
    )

    assert not store.resolve(
        "otro-manager", p["proposal_id"],
        "approved"
    )

    assert store.read("otro-manager") == []
    assert store.get_pending(OWNER) is not None


def test_forbidden_information(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")

    after_turn(
        store, OWNER,
        "El salario individual es 3000 USD",
        "Entendido",
        llm=proposal_llm
    )

    assert store.read(OWNER) == []
    assert store.get_pending(OWNER) is None
    assert store.audit_history(OWNER) == []


def test_conversation_isolation(tmp_path):
    path = tmp_path / "memory.sqlite"
    first = MemoryStore(path, conversation_id="chat-a")
    other = MemoryStore(path, conversation_id="chat-b")

    after_turn(first, OWNER, MESSAGE, "Entendido", llm=proposal_llm)
    proposal = first.get_pending(OWNER)

    assert other.get_pending(OWNER) is None
    assert not other.resolve(OWNER, proposal["proposal_id"], "approved")
    assert first.read(OWNER) == []
    assert first.resolve(OWNER, proposal["proposal_id"], "approved")
    assert first.audit_history(OWNER)[-1]["conversation_id"] == "chat-a"


def test_audit_minimizes_source(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")

    after_turn(
        store, OWNER, MESSAGE + " Gracias por la ayuda.",
        "Entendido", llm=proposal_llm
    )

    pending = store.get_pending(OWNER)
    assert pending is not None
    assert "Gracias" not in pending["origin"]
    assert store.audit_history(OWNER)[0]["origin"] == pending["origin"]


def test_client_data_not_persisted(tmp_path):
    store = MemoryStore(tmp_path / "memory.sqlite")

    after_turn(
        store, OWNER, MESSAGE + " El cliente Juan hizo una compra.",
        "Entendido", llm=proposal_llm
    )

    assert store.get_pending(OWNER) is None
    assert store.audit_history(OWNER) == []
