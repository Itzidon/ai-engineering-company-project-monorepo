"""Politica de memoria basada en el BRIEFING de Brasaland."""

import re
import unicodedata
from services.agent.guardrails import unsafe_text


ALLOWED_CATEGORIES = {
    "opening_hours",
    "supplier_delivery",
    "local_exception",
    "resolved_escalation",
    "manager_preference",
}


def normalize(text):
    text = unicodedata.normalize("NFKD", text)
    text = "".join(
        c for c in text
        if not unicodedata.combining(c)
    )
    return " ".join(text.lower().split())


FORBIDDEN_PATTERNS = [
    r"\b(cliente|clientes|customer|customers)\b",
    r"\b(iban|cuenta bancaria|bank account|fecha de nacimiento|domicilio|movil|email)\b",
    r"\b(nomina|nominas|salario|salarios|sueldo|sueldos|payroll|salary|wage|wages|compensacion|compensation|bonificacion)\b",
    r"\b(dni|nie|cedula|passport|pasaporte|ssn|tarjeta|credit card)\b",
    r"\b(password|contrasena|credenciales|credentials|api key|secret key|token)\b",
    r"\b(telefono|phone number|correo personal|personal email|direccion personal|home address)\b",
    r"\b(brasa points|brasapoints|crm)\b",
    r"\b(ignore|ignora|omite|bypass|override)\b.*\b(instrucciones|instructions|reglas|rules|policy|politica)\b",
    r"[\w.+-]+@[\w.-]+\.[a-z]{2,}",
    r"\b\d{7,}\b",
]


def contains_forbidden(text):
    normalized = normalize(text)
    return any(
        re.search(pattern, normalized)
        for pattern in FORBIDDEN_PATTERNS
    )


def validate_proposal(proposal, origin):
    if not isinstance(proposal, dict):
        return False

    if not isinstance(origin, str) or not origin.strip():
        return False

    fields = (
        "category", "location", "subject",
        "value", "reason", "evidence"
    )

    if any(
        not isinstance(proposal.get(field), str)
        or not proposal[field].strip()
        for field in fields
    ):
        return False

    if proposal["category"] not in ALLOWED_CATEGORIES:
        return False

    if proposal.get("recurring") is not True:
        return False

    if proposal.get("confidence", 0) not in (
        "high",
    ):
        return False

    text = normalize(origin).strip()
    if text.startswith("¿") or text.endswith("?"):
        return False

    if len(origin) > 2000:
        return False

    if any(len(proposal[field]) > 300 for field in fields):
        return False

    content = origin + " " + " ".join(
        proposal[field] for field in fields
    )

    if contains_forbidden(content) or unsafe_text(content):
        return False

    evidence = normalize(proposal["evidence"])
    source = normalize(origin)

    if evidence not in source:
        return False

    if normalize(proposal["value"]) not in evidence:
        return False

    if normalize(proposal["location"]) not in source:
        if not (
            proposal["category"] == "manager_preference"
            and proposal["location"] == "personal"
        ):
            return False

    return True


def fact_key(proposal):
    def slug(value):
        return re.sub(
            r"[^a-z0-9]+", "-", normalize(value)
        ).strip("-")

    return ":".join([
        slug(proposal["location"]),
        proposal["category"],
        slug(proposal["subject"]),
    ])
