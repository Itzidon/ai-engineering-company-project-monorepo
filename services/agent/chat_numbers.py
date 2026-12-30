"""Validación progresiva de cifras documentales."""

import re

NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
TRAILING = re.compile(r"\d+(?:[.,]\d+)*[.,]?\Z")


def validated_chunk(pending, chunk, allowed, *, final=False):
    text = pending + chunk
    tail = None if final else TRAILING.search(text)
    cut = tail.start() if tail else len(text)
    ready = text[:cut]

    if not set(NUMBER.findall(ready)).issubset(allowed):
        return None

    return ready, text[cut:]
