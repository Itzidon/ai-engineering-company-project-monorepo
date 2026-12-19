"""One generator per active department. No access to files or ticket storage."""

import os
import re
from pydantic import BaseModel

PILLARS = "La propuesta combina calidad consistente, experiencia cálida y velocidad de servicio."
VALIDITY = "La oferta tiene una validez de 30 días desde su emisión."
SLA = "El montaje y la entrega requieren al menos 10 días hábiles."
CEO = "Si el valor anual supera 50.000 USD, se requiere aprobación de Mariana Restrepo (CEO) antes de emitir la propuesta final."


def marketing(ctx):
    if ctx["brand"]:
        body = "Acordaremos el uso de ambas marcas en cada sede. La tarifa de marca dependerá de los derechos pactados."
    elif ctx["standard"]:
        body = "Coordinaremos con el cliente la comunicación del menú estándar y la presentación de la marca. La cotización se basará en las raciones y la frecuencia acordadas."
    else:
        body = "Acordaremos la presentación de la marca y la comunicación del servicio con el cliente."
    if ctx["exclusive"]:
        body += " Definiremos el alcance de la exclusividad."
    return body


def operaciones(ctx):
    staffing = (
        "Ajustaremos los turnos a la temporada alta y baja."
        if ctx["season"]
        else "Planificaremos los turnos según la demanda."
    )
    return f"Verificaremos la capacidad de cocina y el personal por turno. {staffing} El coste por servicio incluirá montaje, transporte y horas de trabajo."


def procurement(ctx):
    menu = "el menú estándar" if ctx["standard"] else "el menú solicitado"
    return f"Cotizaremos los insumos para {menu} según el volumen de raciones. Compararemos los plazos de entrega de proveedores antes de confirmar el coste por ración."


def training(ctx):
    return "Desarrollaremos la receta de autor y validaremos el estándar de calidad. Estimaremos el tiempo de desarrollo y el coste de formación por equipo antes de la certificación."


GENERATORS = {
    "marketing": marketing,
    "operaciones": operaciones,
    "procurement": procurement,
    "training": training,
}


def assignment(meta, stream):
    k = stream["key_aspects"]
    source = " ".join([*meta.get("scope", []), meta.get("service_type") or "", *k.get("evidence", [])])
    source = " ".join(source.split()).lower()

    # Normalize English noun modifiers
    source = re.sub(r"\b(\d+)\s+resorts?\b", lambda m: m[1] + (" resort" if int(m[1]) == 1 else " resorts"), source)

    def find(pattern):
        m = re.search(pattern, source)
        return m[0] if m else ""

    return dict(
        department=stream["department_id"],
        client=meta.get("client_name") or "",
        location=meta.get("location") or "",
        service=meta.get("service_type") or "",
        volume=find(r"\b\d+\s+(?:personas|empleados|comensales|guests|people)\b"),
        sites=find(r"\b\d+\s+resorts?\b"),
        duration=find(r"\b(?:un año|\d+ meses)\b"),
        season=bool(find("peak season|temporada alta")),
        brand=bool(find("co.brand|co-marca|ambas marcas|marca compartida")),
        exclusive=bool(find("exclusiv")),
        standard=bool(find("menú estándar|standard menu")),
        aspects=k,
    )


class Copy(BaseModel):
    section: str


def generate(ctx, previous, feedback):
    dept = ctx["department"]
    intro = f"Para {ctx['client'] or 'el cliente'} proponemos {ctx['service'] or 'el servicio solicitado'} en {ctx['location'] or 'la sede por confirmar'}."
    facts = []
    if ctx["volume"]:
        facts.append("Atenderemos a unas " + ctx["volume"] + " por servicio.")
    if ctx["sites"]:
        facts.append("El proyecto abarca " + ctx["sites"] + ".")
    if ctx["duration"]:
        facts.append("La duración prevista es de " + ctx["duration"] + ".")
    body = GENERATORS[dept](ctx)
    terms = [SLA, "Precio pendiente de cotización en COP y USD."]
    if dept == "marketing":
        terms.extend([PILLARS, VALIDITY, CEO])
    if dept == "operaciones" and not ctx["volume"]:
        facts.append("El aforo por servicio queda por confirmar.")
    if dept == "procurement" and not ctx["volume"]:
        facts.append("Pediremos el volumen de raciones antes de cerrar la compra.")
    if os.getenv("RFP_RESPONSE_MODE", "rules") == "openai":
        from ..rfp_intake.model_agents import ask

        policy = ""
        if os.getenv("RFP_RESPONSE_RAG") == "1":
            from data.pipelines.rag import query

            policy = str(
                query(f"Políticas de Brasaland para propuestas B2B de {dept}")
            )[:1500]
        body = ask(
            dept,
            "Redacta el párrafo económico de tu área en español con frases breves. Conserva los conceptos de la base y responde a la tarea. Corrige el borrador según el feedback. Sin números, precios, plazos, competidores ni promesas. El sistema incorpora datos y condiciones.",
            {
                "assignment": ctx,
                "base": body,
                "policy": policy,
                "previous": previous,
                "feedback": feedback,
            },
            Copy,
        ).section
    elif feedback:
        # Regenerate from trusted blocks, discarding unsupported claims in the previous version.
        if "Sustituye el plazo" in feedback:
            terms[0] = (
                "Reservaremos un mínimo de 10 días hábiles para montaje y entrega."
            )
        if "Expresa cada precio" in feedback or "Retira importes" in feedback:
            terms[1] = "El precio se confirmará en COP y USD tras validar las tarifas."
        if "Explica estos aspectos" in feedback:
            body = "El equipo propone estas medidas. " + body
        body = body.replace(". ", ".\n")
        if "volumen" in feedback and not ctx["volume"]:
            facts.append("El volumen de raciones queda por confirmar.")
        if "frases" in feedback:
            intro = f"Cliente previsto: {ctx['client']}. Servicio solicitado: {ctx['service']}. Ubicación: {ctx['location']}."
    return " ".join([intro, *facts, body, *terms])
