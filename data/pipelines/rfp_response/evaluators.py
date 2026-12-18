import os
import re
from concurrent.futures import ThreadPoolExecutor
from .generators import PILLARS

TOPICS = {
    "marketing": ["marca"],
    "operaciones": ["cocina", "personal", "montaje", "coste"],
    "procurement": ["insumos", "volumen", "proveedores", "plazos"],
    "training": ["receta", "desarrollo", "certificación", "tiempo"],
}


def readability(text):
    lengths = [len(s.split()) for s in re.split(r"[.!?]+(?:\s|$)", text) if s.strip()]
    mean = sum(lengths) / max(1, len(lengths))
    longest = max(lengths, default=0)
    score = max(0, 100 - 3 * max(0, mean - 14) - 2 * max(0, longest - 24))
    return {
        "pass": bool(lengths) and score >= 70,
        "score": round(score, 1) if lengths else 0,
        "details": f"Promedio {mean:.1f} palabras por frase. Máximo {longest}. Umbral 70/100.",
    }


def relevance(text, ctx):
    required = [
        *TOPICS[ctx["department"]],
        ctx["client"],
        ctx["service"],
        ctx["location"],
        ctx["volume"],
        ctx["sites"],
        ctx["duration"],
    ]
    if ctx["standard"] and ctx["department"] == "procurement":
        required.append("menú estándar")
    if ctx["season"] and ctx["department"] == "operaciones":
        required.append("temporada")
    if ctx["brand"] and ctx["department"] == "marketing":
        required.append("ambas marcas")
    missing = [
        word for word in required if word and word.casefold() not in text.casefold()
    ]
    if ctx["department"] == "marketing":
        if ctx["exclusive"] and "exclusividad" not in text.lower():
            missing.append("exclusividad")
        if not ctx["exclusive"] and "exclusiv" in text.lower():
            missing.append("retirar exclusividad no solicitada")
        if not ctx["brand"] and re.search("ambas marcas|co.brand|co-marca", text.lower()):
            missing.append("retirar marca compartida no solicitada")
    if not ctx["service"]:
        missing.append("tipo de servicio por confirmar con Marketing")
    return {"pass": not missing, "missing_aspects": missing}


def compliance(text, ctx):
    t = " ".join(text.lower().split())
    # Normalizar plazos sin modificar el borrador original.
    words = "cero uno dos tres cuatro cinco seis siete ocho nueve diez once doce"
    numbers = {word: str(i) for i, word in enumerate(words.split())}
    numbers.update({"un": "1", "una": "1"})

    t = re.sub(
        r"(?<! y )\b(\w+)\b(?=\s+(?:jornadas?|d[ií]as?|horas?)\b)",
        lambda m: numbers.get(m[1], m[1]), t,
    )

    t = re.sub(
        r"\b(?:jornadas?|d[ií]as?)\s+(?:laboral(?:es)?|laborables?|h[aá]bil(?:es)?)\b",
        "días hábiles", t,
    )

    t = re.sub(r"\bjornadas?\b", "días", t)

    errors = {}
    marketing = ctx["department"] == "marketing"
    for sentence in re.split(r"(?<=[.!?])\s+", t):
        if "valor anual supera 50.000 usd" in sentence and "aprobación" in sentence:
            continue
        if re.search(r"\b(?:cop|usd)\b|\$|€|precio|tarifa de \d", sentence):
            if not ("cop" in sentence and "usd" in sentence):
                errors["dual-currency"] = "Expresa cada precio en COP y USD."
            if re.search(r"\d", sentence):
                errors["unverified-price"] = (
                    "Retira importes sin tarifa y cambio validados. Deja el precio pendiente en COP y USD."
                )
    if marketing and not all(
        s in t
        for s in ["calidad consistente", "experiencia cálida", "velocidad de servicio"]
    ):
        errors["pillars"] = "Incluye los tres pilares. " + PILLARS
    if marketing and not re.search(r"validez de 30 días desde (?:su|la) emisión", t):
        errors["validity"] = "Indica validez de 30 días desde su emisión."
    if marketing and not all(
        s in t for s in ["50.000 usd", "anual", "aprobación", "ceo"]
    ):
        errors["ceo-threshold"] = "Exige aprobación de CEO si supera 50.000 USD al año."
    for sentence in re.split(r"(?<=[.!?])\s+", t):
        if re.search(r"montaje|entrega|instalación|delivery|setup", sentence):
            times = re.findall(
                r"\b(\d+)\s*(días? hábiles|d[ií]as?|horas?|days?)", sentence
            )
            if any(
                int(n) < 10 or unit != "días hábiles" for n, unit in times
            ) or re.search(
                r"inmediat|mañana|una semana|menos de 10\b|(?:un|dos|tres|cuatro|cinco|seis|siete|ocho|nueve) días",
                sentence,
            ):
                errors["setup-sla-breach"] = (
                    "Sustituye el plazo de montaje o entrega por al menos 10 días hábiles."
                )
    allowed = set(
        re.findall(
            r"\d+",
            " ".join(
                ctx[k]
                for k in (
                    "client",
                    "service",
                    "location",
                    "volume",
                    "duration",
                    "sites",
                )
            ),
        )
    )
    for segment in re.split(r"(?<=[.!?])\s+", t):
        if segment.startswith("si el valor anual supera 50.000 usd,"):
            continue
        clean = segment.replace("10 días hábiles", "").replace(
            "30 días desde su emisión", ""
        )
        if set(re.findall(r"\d+", clean)) - allowed:
            errors["source-numbers"] = (
                "Retira cifras sin respaldo en el alcance del ticket."
            )
    names = os.getenv(
        "RFP_COMPETITORS",
        "McDonald's,McDonalds,Burger King,KFC,Subway,Wendy's,El Corral,Presto",
    )
    if any(n.strip().lower() in t for n in names.split(",") if n.strip()):
        errors["competitors"] = "Elimina el nombre del competidor."
    return {
        "pass": not errors,
        "rule_ids": list(errors),
        "violations": list(errors.values()),
    }


def evaluate(text, ctx):
    with ThreadPoolExecutor(max_workers=3) as pool:
        a = pool.submit(readability, text)
        b = pool.submit(relevance, text, ctx)
        c = pool.submit(compliance, text, ctx)
        read, rel, comp = a.result(), b.result(), c.result()
    tips = list(comp["violations"])
    if not read["pass"]:
        tips.append("Divide las frases largas. " + read["details"])
    if not rel["pass"]:
        tips.append("Explica estos aspectos: " + ", ".join(rel["missing_aspects"]))
    return dict(
        department_id=ctx["department"],
        readability=read,
        relevance=rel,
        compliance=comp,
        overall_pass=all(v["pass"] for v in (read, rel, comp)),
        feedback_for_generator=" ".join(tips),
    )
