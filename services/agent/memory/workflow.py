"""Flujo de memoria con consentimiento explicito."""

import re

from services.agent.memory.policy import (
    fact_key, normalize, contains_forbidden
)
from services.agent.memory.evaluator import (
    evaluate_memory, classify_decision
)


def approval_is_explicit(message, remaining=""):
    text = normalize(message)

    if remaining:
        suffix = normalize(remaining)
        if not text.endswith(suffix):
            return False
        text = text[:-len(suffix)].strip()

    text = text.strip(" .,;!?¡¿")
    text = re.sub(r"\s+(y|and)$", "", text)
    text = text.strip(" .,;!?¡¿")

    return bool(re.fullmatch(
        r"(si|yes|claro|de acuerdo|confirmo|"
        r"apruebo|i approve|sure)"
        r"(?:[,\s]+(?:guardalo|recuerdalo|"
        r"puedes guardarlo|adelante|"
        r"remember it|save it|please do))?"
        r"|guardalo|recuerdalo|remember it|save it",
        text
    ))


def proposal_question(proposal, language="es"):
    value = proposal["value"]
    key = proposal["fact_key"]

    if language == "en":
        return (
            f"Would you like me to remember "
            f"{key}: {value}?"
        )

    return (
        f"Quieres que recuerde para futuras consultas "
        f"{key}: {value}?"
    )


def before_turn(store, owner, message,
                language="es", llm=None):

    result = {
        "question": message,
        "notice": "",
        "decision": None,
    }

    pending = store.get_pending(owner)

    if pending is None:
        return result

    data = classify_decision(
        message, pending, llm=llm
    )

    decision = data["decision"]
    remaining = data["remaining_question"]

    if decision == "approved":
        if not approval_is_explicit(message, remaining):
            decision = "discarded"

    if remaining and normalize(remaining) not in normalize(message):
        decision = "discarded"

    if decision == "edited":
        origin = pending["origin"] + "\n" + message

        candidate = evaluate_memory(
            origin,
            answer="Considera la ultima correccion del usuario.",
            llm=llm,
        )

        valid = (
            candidate is not None
            and fact_key(candidate) == pending["fact_key"]
            and normalize(candidate["value"])
            in normalize(data["edited_text"])
            and normalize(candidate["value"])
            in normalize(message)
            and not contains_forbidden(origin)
        )

        if valid:
            resolved = store.resolve(
                owner, pending["proposal_id"], "edited"
            )

            new_pending = store.propose(
                owner, fact_key(candidate),
                candidate["value"], origin
            ) if resolved else None

            result["decision"] = "edited"
            result["question"] = remaining

            if new_pending:
                result["notice"] = proposal_question(
                    new_pending, language
                )

            return result

        decision = "discarded"

    resolved = store.resolve(
        owner, pending["proposal_id"], decision
    )

    if not resolved:
        return result

    result["decision"] = decision
    result["question"] = (
        message if decision == "discarded"
        else remaining
    )

    notices = {
        "es": {
            "approved": "Informacion guardada en memoria.",
            "rejected": "No guardare esta informacion.",
            "discarded": "Propuesta de memoria descartada.",
        },
        "en": {
            "approved": "Information saved to memory.",
            "rejected": "I will not save this information.",
            "discarded": "Memory proposal discarded.",
        }
    }

    result["notice"] = notices.get(
        language, notices["es"]
    )[decision]

    return result


def after_turn(store, owner, message, answer,
               language="es", llm=None):

    if not message.strip() or store.get_pending(owner):
        return answer

    candidate = evaluate_memory(
        message, answer, llm=llm
    )

    if candidate is None:
        return answer

    pending = store.propose(
        owner,
        fact_key(candidate),
        candidate["value"],
        message,
    )

    if pending is None:
        return answer

    return (
        answer + "\n\n"
        + proposal_question(pending, language)
    )
