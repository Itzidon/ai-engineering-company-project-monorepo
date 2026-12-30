"""Extractive ES/EN agents. All values are spans of the request."""

import re

from pypdf import PdfReader

TEAMS = {
    "marketing": (
        "Camila Ospina",
        "Concretar marca, exclusividad y validez de la oferta",
        r"brand|marca|exclus|propuesta|proposal|plazo|validez",
    ),
    "operaciones": (
        "Felipe Guerrero",
        "Confirmar cocina, personal, montaje y coste por servicio",
        r"operat|staff|montaje|personal|logística|servicio|office|oficina|resort|semanal|capacity",
    ),
    "procurement": (
        "Lucía Fernández",
        "Cotizar insumos por volumen y confirmar plazos de proveedores",
        r"men[uú]|personas|empleados|comensales|properties|pricing|cost|presupuesto|insumos|contract value|suministro",
    ),
    "training": (
        "Jake Morrison",
        "Estimar desarrollo de receta y certificación del equipo",
        r"signature|de autor|certific|estándar nuevo|nuevo estándar|receta nueva|nueva receta|nuevo men[uú]|custom menu|new recipe",
    ),
}


def convert(path):
    reader = PdfReader(path)
    pages = [p.extract_text().replace("\x7f", "-").strip() for p in reader.pages]
    if not pages or not all(pages):
        raise ValueError("PDF sin capa de texto")
    return "\n\n".join(f"## Página {i}\n\n{p}" for i, p in enumerate(pages, 1))


def plain(md):
    return re.sub(r"\s+", " ", re.sub(r"(?m)^## Página \d+$", "", md)).strip()


def match(pattern, text):
    m = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    return m[1].strip() if m else None


def classify(md):
    t = plain(md)
    service = match(
        r"(catering(?: semanal)?|concession|concesión|alianza de marca|co-brand\w*|co-marca|almuerzos?)",
        t,
    )
    intent = re.search(
        r"\b(rfp|propuestas?|proposal|cotiza\w*|presupuesto|solicita\w*|buscamos|seeking|necesitamos|precios)\b",
        t,
        re.IGNORECASE,
    )
    scope = re.search(
        r"\d+\s*(?:personas|resorts?|empleados|ubicaciones|comensales|meses|sedes|guests|people)|semanal|weekly|recurrente|scope of work|alcance|exclusiv|eventos?",
        t,
        re.IGNORECASE,
    )
    ok = bool(service and intent and scope)
    return {
        "valid": ok,
        "reason": "Solicitud comercial con alcance"
        if ok
        else "Falta servicio B2B, intención de propuesta o alcance concreto. Revisar con Marketing.",
    }


def metadata(md):
    t = plain(md)
    words = re.findall(r"[^\W\d_]+", t)
    sentences = max(1, len(re.findall(r"[.!?]+(?: |$)", t)))
    syllables = sum(
        max(1, len(re.findall("[aeiouáéíóúüy]+", w.lower()))) for w in words
    )
    n = max(1, len(words))
    size = len(words) / sentences
    return dict(
        client_name=match(
            r"^(?:Issuing Organization:|Cliente:|Somos)\s*([^\n]+?)(?:, una |$)", md
        ),
        location=match(r"oficina en (.+?)(?: y |[.,]|$)", md)
        or match(
            r"(?:oficina en |properties in |ubicación:\s*|lugar:\s*)([^.,\n]+)", md
        ),
        service_type=match(r"(co-branded .+?concession)", md)
        or match(
            r"(catering(?: semanal)?|concession|concesión|co-brand\w*|co-marca|alianza de marca|almuerzos?)",
            t,
        ),
        scope=[
            s.strip()
            for s in re.split(r"(?<=[.!?])\s+|\s+-\s+", t)
            if re.search(
                r"\d+\s*(?:personas|empleados|resort|comensales|ubicaciones|meses|sedes|guests|people)|contrato por|semanal|weekly|exclusiv|recurrente",
                s,
                re.IGNORECASE,
            )
        ],
        deadline=match(r"(?:Proposal Due Date:|fecha límite:|plazo:)\s*([^\n]+)", md)
        or match(r"(antes del \d+ de \w+(?: de \d{4})?)", t),
        budget_range=match(r"(?:contract value:|budget:|presupuesto:)\s*([^\n]+)", md),
        readability=dict(
            words=len(words),
            sentences=sentences,
            words_per_sentence=round(size, 2),
            flesch_kincaid_approx=round(0.39 * size + 11.8 * syllables / n - 15.59, 2),
            estimated_tokens=(len(md) + 3) // 4,
        ),
    )


def orchestrate(md, meta):
    chunks = re.split(r"(?<=[.!?])\s+|\s+-\s+", plain(md))
    active = ["marketing"]
    if re.search(
        r"catering|concesi[oó]n|concession|almuerzo|food|men[uú]|insumos",
        md,
        re.IGNORECASE,
    ):
        active.extend(["operaciones", "procurement"])
    if re.search(TEAMS["training"][2], plain(md), re.IGNORECASE):
        active.append("training")
    return {
        d: [c for c in chunks if re.search(TEAMS[d][2], c, re.IGNORECASE)]
        for d in active
    }


def worker(dept, meta, extracts):
    contact, task, _ = TEAMS[dept]
    missing = [
        k
        for k in ("client_name", "location", "scope", "deadline", "budget_range")
        if not meta.get(k)
    ]
    if dept in ("operaciones", "procurement") and not re.search(
        r"\d+\s*(personas|empleados|comensales|guests|people)",
        str(meta["scope"]),
        re.IGNORECASE,
    ):
        missing.append("comensales por servicio")
    return dict(
        department_id=dept,
        contact=contact,
        key_aspects=dict(
            task=task + " · " + meta["service_type"],
            evidence=extracts,
            open_questions=missing,
        ),
    )


def synthesize(ticket_id, meta, sections):
    sections = sorted(sections, key=lambda s: list(TEAMS).index(s["department_id"]))
    if [s["department_id"] for s in sections] != meta["departments_needed"]:
        raise ValueError("Incomplete analysis")
    return dict(
        ticket_id=ticket_id,
        metadata=meta,
        workstreams=sections,
        summary="\n".join(
            s["contact"] + " — " + s["key_aspects"]["task"] for s in sections
        ),
    )
