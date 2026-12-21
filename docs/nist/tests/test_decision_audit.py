import json
import logging
import pytest

from services.agent.graph import route_question
from services.agent.decision_audit import audit_decision


@pytest.mark.parametrize("question,action,reason", [
    ("Estado del ticket 1",
     "ticket_lookup",
     "ticket_identifier_detected"),
    ("Stock de Chimichurri",
     "inventory_lookup",
     "inventory_product_detected"),
    ("Beneficios del nivel Oro",
     "retrieve",
     "knowledge_retrieval_required"),
    ("Estado del ticket 1 y beneficios del nivel Oro",
     "prepare_sources",
     "multiple_sources_required"),
    ("",
     "invalid_question",
     "empty_input"),
])
def test_decision_logging(question, action, reason, caplog):
    with caplog.at_level(
        logging.INFO,
        logger="brasaland.ai.audit"
    ):
        result = route_question({"question": question})

    assert result == action

    records = [
        r for r in caplog.records
        if r.name == "brasaland.ai.audit"
    ]

    assert len(records) == 1

    event = json.loads(records[0].getMessage())

    assert event["action"] == action
    assert event["reason"] == reason
    assert event["timestamp"]
    assert event["agent"] == "manager_support"
    assert set(event) == {
        "timestamp", "event", "agent", "action", "reason"
    }

    if question:
        assert question not in records[0].getMessage()


def test_unknown_action_rejected():
    with pytest.raises(ValueError):
        audit_decision("unknown_action")
