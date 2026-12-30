"""Extraccion de correcciones operativas explicitas."""

import re
from services.agent.memory.policy import contains_forbidden

WORDS = r"[a-záéíóúüñ]+(?:[ -][a-záéíóúüñ]+){0,4}?"
DAY = r"(?:lunes|martes|miércoles|miercoles|jueves|viernes|sábado|sabado|domingo)"
DAYS = rf"{DAY}(?:\s+y\s+{DAY})?"

SUPPLIER = re.compile(
    rf"(?:en realidad\s+)?(?:el\s+)?proveedor\s+de\s+"
    rf"(?P<subject>{WORDS})\s+(?:en|de)\s+"
    rf"(?P<location>{WORDS})"
    rf"(?:\s*(?:,|\.\.\.|…)\s*(?:espera\s*,?\s*)?"
    rf"es\s+(?P<corrected>{WORDS}))?"
    rf"\s*,?\s+entrega\s+(?:los\s+)?"
    rf"(?P<value>{DAYS})"
    rf"(?:\s*,?\s+no\s+(?:los\s+)?{DAYS}"
    rf"(?:\s+como\s+dijiste\s+antes)?)?[.!]?",
    re.IGNORECASE,
)

HOUR = (
    r"(?:(?:0?[1-9]|1[0-2])"
    r"(?::[0-5]\d)?\s*(?:am|pm)"
    r"|(?:[01]?\d|2[0-3]):[0-5]\d)"
)

SCOPE = (
    rf"(?:los fines de semana|los {DAYS}"
    rf"|de {DAY} a {DAY}|todos los d[ií]as)"
)

HOURS = re.compile(
    rf"(?:la\s+|el\s+)?"
    rf"(?:location|ubicaci[oó]n|sucursal|local)"
    rf"\s+de\s+(?P<location>{WORDS})"
    rf"\s+(?:ahora\s+)?cierra\s+a\s+las\s+"
    rf"(?P<value>{HOUR}(?:\s+{SCOPE})?)"
    rf"(?:,\s*cambi[oó]\s+el\s+mes\s+pasado)?[.!]?",
    re.IGNORECASE,
)


def extract_explicit(message):
    if not message or contains_forbidden(message):
        return None

    text = message.strip()

    if "?" in text or len(text) > 300:
        return None

    for pattern, category in (
        (SUPPLIER, "supplier_delivery"),
        (HOURS, "opening_hours"),
    ):
        match = pattern.fullmatch(text)

        if not match:
            continue

        fields = match.groupdict()

        # Bloquear negaciones absorbidas por los campos
        for field in ("subject", "location", "corrected"):
            content = fields.get(field) or ""

            if re.search(
                r"\b(?:no|nunca|jamas|jamás|tampoco|not|never)\b",
                content,
                re.IGNORECASE,
            ):
                return None

        location = fields.get("corrected") or fields["location"]

        if " de " in location.lower():
            return None

        return {
            "category": category,
            "location": location,
            "subject": fields.get("subject") or "cierre",
            "value": fields["value"],
            "reason": "Correccion operativa recurrente",
            "evidence": text,
            "recurring": True,
            "confidence": "high",
        }

    return None
