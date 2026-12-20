from types import SimpleNamespace
from services.agent.chat_followup import search_text


def test_resume_after_interruption():
    question = "Explica el protocolo de desperdicio"
    followup = (
        "Espera, resúmelo únicamente en tres puntos "
        "clave para un gerente de restaurante."
    )
    messages = [
        SimpleNamespace(role="user", content=question),
        SimpleNamespace(
            role="assistant",
            content="Respuesta parcial",
            status="interrupted",
        ),
        SimpleNamespace(role="user", content=followup),
    ]
    assert search_text(messages, followup) == question


def test_new_topic():
    messages = [
        SimpleNamespace(role="user", content="Desperdicio")
    ]
    question = "¿Qué indica la guía de alérgenos?"
    assert search_text(messages, question) == question


def test_new_conversation():
    assert search_text([], "Resúmelo") == "Resúmelo"
