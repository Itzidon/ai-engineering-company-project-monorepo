from operator import add
from typing import Annotated, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from .agents import classify, convert, metadata, orchestrate, synthesize, worker


class State(TypedDict, total=False):
    path: str
    ticket_id: str
    md: str
    decision: dict
    meta: dict
    jobs: dict
    sections: Annotated[list, add]
    handoff: dict


def plan(s):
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
builder.add_node("markdown", lambda s: {"md": convert(s["path"])})
builder.add_node("classifier", lambda s: {"decision": classify(s["md"])})
builder.add_node("orchestrator", plan)
builder.add_node("worker", lambda job: {"sections": [worker(**job)]})
builder.add_node(
    "synthesizer",
    lambda s: {"handoff": synthesize(s["ticket_id"], s["meta"], s["sections"])},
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
