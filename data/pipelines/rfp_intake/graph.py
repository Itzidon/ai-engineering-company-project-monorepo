import os
from contextvars import ContextVar
from operator import add
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from .agents import classify, convert, metadata, orchestrate, synthesize, worker


from . import model_agents


from ..rfp_trace import traced

on_valid = ContextVar("on_valid", default=None)


class State(TypedDict, total=False):
    trace: Annotated[list, add]
    mode: str
    path: str
    ticket_id: str
    md: str
    decision: dict
    meta: dict
    jobs: dict
    sections: Annotated[list, add]
    handoff: dict


@traced("markdown")
def ingest(s):
    mode = os.getenv("RFP_MODE", "rules")
    if mode not in ("rules", "openai"):
        raise ValueError("Invalid RFP_MODE")
    return {"mode": mode, "md": convert(s["path"])}


@traced("classifier")
def decide(s):
    fn = model_agents.classify_document if s["mode"] == "openai" else classify
    decision = fn(s["md"])
    notify = on_valid.get()

    if decision["valid"] and notify:
        notify(s["md"])

    return {"decision": decision}


@traced("worker")
def execute(job):
    fn = model_agents.analyze if job["meta"].get("mode") == "openai" else worker
    return {"sections": [fn(**job)]}


@traced("synthesizer")
def finish(s):
    fn = model_agents.summarize if s["mode"] == "openai" else synthesize
    return {"handoff": fn(s["ticket_id"], s["meta"], s["sections"])}


@traced("orchestrator")
def plan(s):
    if s["mode"] == "openai":
        return model_agents.plan_document(s["md"])
    meta = metadata(s["md"])
    jobs = orchestrate(s["md"], meta)
    meta["departments_needed"] = list(jobs)
    return {"meta": meta, "jobs": jobs}


def distribute(s):
    return [
        Send("worker", dict(dept=d, meta=s["meta"], extracts=ex))
        for d, ex in s["jobs"].items()
    ]


builder = StateGraph(State)
builder.add_node("markdown", ingest)
builder.add_node("classifier", decide)
builder.add_node("orchestrator", plan)
builder.add_node("worker", execute)
builder.add_node(
    "synthesizer",
    finish,
)
builder.add_edge(START, "markdown")
builder.add_edge("markdown", "classifier")
builder.add_conditional_edges(
    "classifier", lambda s: "orchestrator" if s["decision"]["valid"] else END
)
builder.add_conditional_edges("orchestrator", distribute)
builder.add_edge("worker", "synthesizer")
builder.add_edge("synthesizer", END)
graph = builder.compile(name="rfp_intake")
