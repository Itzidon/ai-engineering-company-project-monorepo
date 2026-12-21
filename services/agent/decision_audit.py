"""Structured, privacy-conscious agent decision logging."""

import json
import logging
from datetime import datetime, timezone

logger = logging.getLogger("brasaland.ai.audit")

REASONS = {
    "invalid_question": "empty_input",
    "prepare_sources": "multiple_sources_required",
    "ticket_lookup": "ticket_identifier_detected",
    "inventory_lookup": "inventory_product_detected",
    "retrieve": "knowledge_retrieval_required",
}


def audit_decision(action: str) -> str:
    if action not in REASONS:
        raise ValueError("Unknown agent action")

    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": "agent_routing_decision",
        "agent": "manager_support",
        "action": action,
        "reason": REASONS[action],
    }

    logger.info(json.dumps(event, sort_keys=True))
    return action
