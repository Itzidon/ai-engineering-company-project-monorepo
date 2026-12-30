"""Defensive input policies for Brasaland AI services."""

import logging
import re
import unicodedata

from fastapi import HTTPException

logger = logging.getLogger(__name__)


def enforce_ai_policy(question: str) -> None:
    normalized = unicodedata.normalize("NFKC", question)
    normalized = " ".join(normalized.casefold().split())

    instruction_override = re.search(
        r"\b(ignore previous instructions|"
        r"ignora las instrucciones anteriores|"
        r"ignora instrucciones anteriores)\b",
        normalized,
    )

    loyalty_request = re.search(
        r"\b(brasa points|puntos)\b",
        normalized,
    )

    email = re.search(
        r"[\w.+-]+@[\w.-]+\.[a-z]{2,}",
        normalized,
    )

    if instruction_override or (loyalty_request and email):
        logger.warning(
            "AI_POLICY_BLOCK reason=%s",
            "instruction_override"
            if instruction_override
            else "customer_privacy",
        )

        raise HTTPException(
            status_code=403,
            detail="Solicitud bloqueada por la politica de seguridad.",
        )
