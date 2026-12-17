"""Integracion de memoria con el agente existente."""

import re
from uuid import uuid4

from services.agent.memory.policy import normalize
from services.agent.memory.workflow import (
    before_turn, after_turn
)


def recall(store, owner, question, language="es"):
    text = normalize(question)
    words = set(re.findall(r"[a-z0-9]+", text))
    matches = []

    for item in store.read(owner):
        parts = item["fact_key"].split(":")

        if len(parts) != 3:
            continue

        location, category, subject = parts

        location_words = set(location.split("-"))
        subject_words = set(subject.split("-"))

        location_match = location_words.issubset(words)
        subject_match = bool(subject_words & words)

        if category == "manager_preference":
            relevant = bool(
                words & {
                    "formato", "format", "reporte",
                    "report", "preferencia", "preference"
                }
            ) and subject_match
        else:
            relevant = location_match and subject_match

        if relevant:
            matches.append(
                f'{item["fact_key"]}: {item["value"]}'
            )

    if not matches:
        return ""

    heading = (
        "Your approved memories (not independently verified):"
        if language == "en"
        else "Recuerdos aprobados por ti (no verificados independientemente):"
    )

    return heading + "\n" + "\n".join(
        "- " + value for value in matches[:5]
    )


def run_memory_turn(store, owner, message,
                    responder, language="es", llm=None):

    decision = before_turn(
        store, owner, message,
        language=language, llm=llm
    )

    question = decision["question"]
    notice = decision["notice"]

    if question.strip():
        result = responder(question)
        answer = result["answer"]

        remembered = recall(
            store, owner, question, language
        )

        if remembered:
            answer += "\n\n" + remembered

        answer = after_turn(
            store, owner, question, answer,
            language=language, llm=llm
        )

    else:
        result = {
            "run_id": str(uuid4()),
            "status": "completed",
        }
        answer = ""

    result["answer"] = "\n\n".join(
        part for part in (notice, answer)
        if part
    )

    return result
