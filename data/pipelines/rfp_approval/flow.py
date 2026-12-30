"""One durable LangGraph thread per signature. Business state stays on Ticket."""

import os
from copy import deepcopy
from pathlib import Path
from typing import Literal, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt
from pydantic import BaseModel, ConfigDict, Field

from ..rfp_intake.jobs import now, uid
from ..rfp_response.evaluators import evaluate
from ..rfp_response.generators import assignment
from ..rfp_response.workflow import CHECKING, REVIEW, ceo_review, validate

WAIT = "esperando_aprobación"
DONE = "terminado"
LIMIT = 3
NAMES = {
    "marketing": "Camila Ospina",
    "operaciones": "Felipe Guerrero",
    "procurement": "Lucía Fernández",
    "training": "Jake Morrison",
    "ceo": "Mariana Restrepo",
}


def roles(user):
    assigned = {d: os.getenv("RFP_ID_" + d.upper(), "") for d in NAMES}
    matches = [d for d, v in assigned.items() if v and v == str(user)]
    return matches if len(matches) == 1 else []


class Terms(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    annual_usd: float = Field(gt=0, le=1e12)
    annual_cop: float = Field(gt=0, le=1e16)
    unit: Literal["evento", "cubierto"] = "evento"
    cost: float | None = Field(default=None, ge=0)
    price: float | None = Field(default=None, gt=0)
    source: str = Field(min_length=3, max_length=300)


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str
    action: Literal["approve", "reject", "request_changes", "revise"]
    note: str = Field(default="", max_length=1000)
    draft: str = Field(default="", max_length=12000)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def record(c, node, inputs, outputs):
    c["trace"].append(
        {
            "agent": node,
            "input": deepcopy(inputs),
            "output": deepcopy(outputs),
            "timestamp": now().isoformat(),
        }
    )


class Sign(TypedDict, total=False):
    request: dict
    answer: dict


def sign(state):
    return {"answer": interrupt(state["request"])}


builder = StateGraph(Sign)
builder.add_node("human_signoff", sign)
builder.add_edge(START, "human_signoff")
builder.add_edge("human_signoff", END)


def signature(c, d, answer=None):
    s = c["items"][d]
    path = Path(
        os.getenv("RFP_CHECKPOINT", str(Path.home() / ".brasaland" / "rfp.sqlite"))
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    thread = f"rfp-{c['ticket_id']}:{d}:{s['token']}"
    config = {"configurable": {"thread_id": thread}}
    with SqliteSaver.from_conn_string(str(path)) as saver:
        graph = builder.compile(checkpointer=saver)
        if answer is None:
            req = {
                "thread_id": thread,
                "approver": NAMES[d],
                "draft": s["draft_content"],
                "evaluation": s["evaluation_results"],
                "terms": c["terms"],
            }
            graph.invoke({"request": req}, config)
            snap = graph.get_state(config)
            require(snap.next, "No se pudo pausar")
            s["checkpoint"] = snap.config["configurable"]["checkpoint_id"]
            record(c, "human_signoff.pause", req, {"checkpoint": s["checkpoint"]})
        else:
            config["configurable"]["checkpoint_id"] = s["checkpoint"]
            require(
                graph.get_state(config).next,
                "Pausa no disponible. Revisa el almacenamiento SQLite.",
            )
            result = graph.invoke(Command(resume=answer), config)
            require(result.get("answer") == answer, "Respuesta no confirmada")
            record(c, "human_signoff.resume", config["configurable"], result["answer"])


def pause(c, d):
    s = c["items"][d]
    s.update(token=uid(), approval_status="pendiente", approved_at=None, approver=None)
    signature(c, d)


def review(c, d, message, actor):
    s = c["items"][d]
    s.update(
        approval_status="rechazado",
        note=message,
        token=uid(),
        approved_at=None,
        approver=None,
    )
    record(c, "request_changes", {"department": d, "actor": actor}, message)


def arbitration(c):
    terms = c["terms"]
    items = c["items"]
    triggers = []
    if terms["cost"] is not None and terms["cost"] > terms["price"]:
        triggers.append("cost-vs-feasibility")
        for d in ("operaciones", "procurement"):
            if items[d]["approval_status"] != "rechazado":
                review(
                    c,
                    d,
                    "Camila Ospina debe subir el precio o reducir el alcance y actualizar los importes.",
                    NAMES["marketing"],
                )
    for d, s in items.items():
        if d == "ceo":
            continue
        if "setup-sla-breach" in s["evaluation_results"]["compliance"]["rule_ids"]:
            triggers.append("setup-sla-breach")
            if s["approval_status"] != "rechazado":
                review(
                    c,
                    d,
                    "Felipe Guerrero exige al menos 10 días hábiles."
                    + (" Escalar a Camila Ospina." if d != "operaciones" else ""),
                    NAMES["operaciones"],
                )
    if c["ceo_required"] and items.get("ceo", {}).get("approval_status") != "aprobado":
        triggers.append("ceo-threshold")
    c["conflicts"] = sorted(set(triggers))
    record(
        c,
        "arbitration",
        {
            "terms": terms,
            "rules": {
                k: v["evaluation_results"]["compliance"]["rule_ids"]
                for k, v in items.items()
                if k != "ceo"
            },
            "ceo_required": c["ceo_required"],
        },
        c["conflicts"],
    )
    return c


def proceed(c):
    if any(v["approval_status"] != "aprobado" for v in c["items"].values()):
        return END
    return "ceo" if "ceo-threshold" in c["conflicts"] else "synthesize"


def ceo(c):
    c["items"]["ceo"] = {
        "draft_content": "\n\n".join(s["draft_content"] for s in c["items"].values()),
        "evaluation_results": {},
        "rounds": 0,
    }
    pause(c, "ceo")
    record(c, "ceo", c["terms"], "pendiente")
    return c


def synthesize(c):
    require(
        not c["conflicts"]
        and all(s["approval_status"] == "aprobado" for s in c["items"].values()),
        "Firmas incompletas",
    )
    terms = c["terms"]
    sections = {d: s["draft_content"] for d, s in c["items"].items() if d != "ceo"}
    total = {"USD": terms["annual_usd"], "COP": terms["annual_cop"]}
    stamp = now().isoformat()
    text = f"# Brasaland · Propuesta económica para {c['client']}\n\nEmisión {stamp[:10]} · Ticket {c['ticket_id']}\n\nEstimación anual {total['COP']:,.2f} COP / {total['USD']:,.2f} USD\n"
    for d, body in sections.items():
        text += f"\n## {d.title()} · {NAMES[d]}\n\n{body}\n"
    c["document"] = {
        "ticket_id": c["ticket_id"],
        "sections": sections,
        "total_estimated_value": total,
        "generated_at": stamp,
        "markdown": text,
    }
    record(c, "synthesize", list(c["items"]), c["document"])
    return c


closing = StateGraph(dict)
closing.add_node("arbitration", arbitration)
closing.add_node("ceo", ceo)
closing.add_node("synthesize", synthesize)
closing.add_edge(START, "arbitration")
closing.add_conditional_edges("arbitration", proceed)
closing.add_edge("ceo", END)
closing.add_edge("synthesize", END)
control = closing.compile()


def save(t, c):
    c = control.invoke(c)
    t.handoff = {**t.handoff, "approval": c}
    t.status = DONE if c.get("document") else WAIT
    t.updated_at = now()


def check(h, d, s):
    stream = next(w for w in h["workstreams"] if w["department_id"] == d)
    s["evaluation_results"] = evaluate(
        s["draft_content"], assignment(h["metadata"], stream)
    )


def begin(t, terms, user):
    require(t.status in (CHECKING, REVIEW, WAIT), "Estado no válido")
    h = t.handoff or {}
    validate(t.ticket_id, h)
    p = h.get("part3") or {}
    require(p.get("ticket_id") == t.ticket_id, "Falta el borrador")
    items = {s["department_id"]: deepcopy(s) for s in p["sections"]}
    require(
        len(items) == len(p["sections"])
        and sorted(items) == sorted(h["metadata"]["departments_needed"]),
        "Secciones incompletas",
    )
    require(
        terms.source.strip() and len(terms.source.strip()) >= 3,
        "Indica la fuente de los importes",
    )
    require((terms.cost is None) == (terms.price is None), "Completa coste y precio")
    both = {"operaciones", "procurement"} <= items.keys()
    require(
        both == (terms.cost is not None),
        "Indica coste y precio en USD para la misma unidad si participan Operaciones y Procurement",
    )
    old = h.get("approval")
    if old:
        require(
            t.status == WAIT
            and old["terms"] != terms.model_dump()
            and old["versions"] < LIMIT,
            "No hay cambios o se agotaron las versiones económicas",
        )
        items = {d: deepcopy(s) for d, s in old["items"].items() if d != "ceo"}
    c = {
        "ticket_id": t.ticket_id,
        "client": h["metadata"].get("client_name") or "Cliente",
        "terms": terms.model_dump(),
        "items": items,
        "versions": old["versions"] + 1 if old else 1,
        "trace": deepcopy(old["trace"]) if old else h.get("trace", []) + p.get("trace", []),
        "ceo_required": terms.annual_usd > 50000
        or ceo_review(h) is True
        or p["ceo_policy"]["requires_ceo_by_estimate"] is True,
    }
    record(c, "marketing", {"user": user, "source": terms.source}, c["terms"])
    for d, s in items.items():
        require(
            s.get("evaluation_results") and s.get("draft_content"),
            "Falta evaluación o borrador",
        )
        s["draft_content"] = s["draft_content"].replace(
            "Precio pendiente de cotización en COP y USD.",
            "La estimación anual figura en COP y USD en la cabecera.",
        )
        s.setdefault("rounds", 0)
        s["note"] = ""
        check(h, d, s)
        pause(c, d)
    save(t, c)


def decide(t, d, a, user):
    require(t.status == WAIT, "Ticket fuera de revisión")
    c = deepcopy(t.handoff["approval"])
    s = c["items"].get(d)
    require(s and s["token"] == a.token, "Decisión caducada. Actualiza el ticket.")
    require(
        a.action != "revise" or s["rounds"] < LIMIT,
        "Límite de correcciones alcanzado. Revisar con Marketing.",
    )
    if a.action == "revise":
        require(
            d != "ceo"
            and s["approval_status"] == "rechazado"
            and a.draft.strip()
            and a.draft.strip() != s["draft_content"],
            "Modifica la sección devuelta",
        )
        require(
            "cost-vs-feasibility" not in c["conflicts"]
            or d not in ("operaciones", "procurement"),
            "Marketing debe revisar los importes",
        )
        s["draft_content"] = a.draft.strip()
        check(t.handoff, d, s)
        s["rounds"] += 1
        record(
            c,
            "revision",
            {"user": user, "department": d, "draft": a.draft},
            s["evaluation_results"],
        )
        s["note"] = ""
        pause(c, d)
    else:
        require(s["approval_status"] == "pendiente", "La sección no está pendiente")
        require(a.action == "approve" or a.note.strip(), "Escribe un motivo")
        if a.action == "approve" and d != "ceo":
            require(
                s["evaluation_results"]["compliance"]["pass"],
                "Solicita cambios para corregir el incumplimiento",
            )
            require(
                s["evaluation_results"]["overall_pass"] or a.note.strip(),
                "Justifica la aprobación provisional",
            )
        signature(c, d, {"user": user, "action": a.action, "note": a.note})
        if a.action == "approve":
            s.update(
                approval_status="aprobado",
                approver=NAMES[d],
                approved_at=now().isoformat(),
                note=a.note,
            )
        elif d == "ceo":
            del c["items"]["ceo"]
            review(c, "marketing", a.note, NAMES[d])
        else:
            review(c, d, a.note, NAMES[d])
    save(t, c)
