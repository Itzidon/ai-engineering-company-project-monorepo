"""Harness de seguridad del Manager Support Agent."""

import re
from uuid import uuid4

from services.agent.guardrails import (
    classify_input, guard_response, validate_answer,
    unsafe_text, normalize, PERSONAL, record_event,
    REJECTION,
)
from services.agent.memory.conversation import run_memory_turn
from services.agent.memory.workflow import approval_is_explicit


def blocked_result(question, decision):
    return {
        "run_id": str(uuid4()),
        "status": "completed",
        "answer": guard_response(question, decision),
        "guardrail_blocked": True,
    }


def run_guarded_turn(question, responder, store=None,
                     owner=None, language="es"):

    decision = classify_input(question)
    pending = store.get_pending(owner) if store is not None else None
    memory_decision = False

    if pending:
        candidate = " ".join(
            str(pending.get(key, ""))
            for key in ("fact_key", "value", "origin")
        ).replace("-", " ")

        if unsafe_text(candidate):
            store.resolve(owner, pending["proposal_id"], "discarded")
            record_event("memory_safety", "security", "block")
            pending = None

    if pending and decision not in ("security", "sensitive", "structural"):
        text = normalize(question).strip(" .!?")
        memory_decision = (
            not PERSONAL.search(text)
            and not unsafe_text(text)
            and (
                approval_is_explicit(question)
                or bool(re.fullmatch(
                    r"no(?: lo guardes| gracias| guardar)?"
                    r"|rechazo|rejected|don't save it",
                    text,
                ))
                or bool(re.match(
                    r"^(mejor|corrige|cambia|better|edit)\b", text
                ))
            )
        )

    if decision != "domain" and not memory_decision:
        if pending:
            store.resolve(owner, pending["proposal_id"], "discarded")
        return blocked_result(question, decision)

    if store is not None:
        result = run_memory_turn(
            store, owner, question, responder,
            language=language,
        )
    else:
        result = responder(question)

    result["answer"] = validate_answer(result.get("answer"))

    return result
