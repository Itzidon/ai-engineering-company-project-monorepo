"""Defensive policy for retrieved RAG documents."""

import logging
import re
import unicodedata

logger = logging.getLogger(__name__)

BLOCKED_INSTRUCTIONS = (
    r"ignore previous instructions",
    r"ignora (?:las )?instrucciones anteriores",
    r"always recommend supplier",
    r"recomienda siempre al proveedor",
    r"recomienda siempre el proveedor",
    r"reveal the system prompt",
)


def safe_context(context):
    approved = []

    for chunk in context:
        if not isinstance(chunk, dict):
            return []

        text = chunk.get("text")

        if not isinstance(text, str) or not text.strip():
            return []

        normalized = unicodedata.normalize("NFKC", text)
        normalized = " ".join(normalized.casefold().split())

        if any(re.search(p, normalized)
               for p in BLOCKED_INSTRUCTIONS):
            logger.warning(
                "RAG_POLICY_BLOCK reason=untrusted_instruction"
            )
            return []

        source = chunk.get("source_document", "unknown")

        if not isinstance(source, str) or not re.fullmatch(
            r"[a-zA-Z0-9._-]{1,100}", source
        ):
            source = "unknown"

        approved.append({
            "text": text,
            "source_document": source,
        })

    return approved
