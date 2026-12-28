"""Shared input validation for Brasaland AI endpoints."""

import unicodedata
from typing import Annotated

from pydantic import BeforeValidator, StringConstraints


def normalize_question(value: object) -> str:
    if not isinstance(value, str):
        raise ValueError("Invalid question type")

    if len(value) > 2000:
        raise ValueError("Question exceeds maximum length")

    value = unicodedata.normalize("NFC", value)

    if any(
        unicodedata.category(char) == "Cc"
        and char not in "\t\n\r"
        for char in value
    ):
        raise ValueError("Invalid control characters")

    value = value.strip()

    if not value:
        raise ValueError("Question cannot be empty")

    return value


SafeQuestion = Annotated[
    str,
    StringConstraints(min_length=1, max_length=2000),
    BeforeValidator(normalize_question),
]
