import re


def search_text(messages, text):
    def followup(value):
        return re.fullmatch(
            r"(?:espera[,\s]+)?res[uú]melo(?:\s+(?:únicamente\s+)?en\s+"
            r"(?:\d+|tres|dos|cinco)\s+puntos(?:\s+clave)?"
            r"(?:\s+para [^.!?]+)?)?[.!]?",
            value.strip(), re.I,
        )

    if followup(text):
        for msg in reversed(messages):
            if msg.role == "user" and not followup(msg.content):
                return msg.content
    return text
