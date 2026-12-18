import re

"""Parallel departments, each with a bounded independent evaluation loop."""

from concurrent.futures import ThreadPoolExecutor
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from .generators import assignment, generate, GENERATORS
from .evaluators import evaluate

WRITING = "generando_borrador"
CHECKING = "en_evaluación"
REVIEW = "needs_human_review"
LIMIT = 3


def validate(key, h):
    if not isinstance(h, dict) or h.get("ticket_id") != key or not h.get("summary"):
        raise ValueError("Missing or mismatched handoff")
    ids = [s["department_id"] for s in h["workstreams"]]
    if (
        "marketing" not in ids
        or len(ids) != len(set(ids))
        or not set(ids) <= GENERATORS.keys()
        or sorted(ids) != sorted(h["metadata"]["departments_needed"])
    ):
        raise ValueError("Invalid workstreams")
    for item in h["workstreams"]:
        if not item["key_aspects"].get("task") or not item.get("contact"):
            raise ValueError("Incomplete workstream")


from typing import Annotated
from operator import add
from ..rfp_trace import traced

class State(TypedDict, total=False):
    trace: Annotated[list, add]
    ctx: dict
    attempt: int
    draft: str
    result: dict
    report: object


@traced("generate")
def write(state):
    feedback = state.get("result", {}).get("feedback_for_generator", "")
    number = state.get("attempt", 0) + 1
    state["report"](WRITING, number, None, None)
    draft = generate(state["ctx"], state.get("draft", ""), feedback)
    return {"draft": draft, "attempt": number}


@traced("evaluate")
def check(state):
    state["report"](CHECKING, state["attempt"], state["draft"], None)
    result = evaluate(state["draft"], state["ctx"])
    state["report"](CHECKING, state["attempt"], state["draft"], result)
    return {"result": result}


def route(state):
    return (
        END
        if state["result"]["overall_pass"] or state["attempt"] >= LIMIT
        else "generate"
    )


builder = StateGraph(State)
builder.add_node("generate", write)
builder.add_node("evaluate", check)
builder.add_edge(START, "generate")
builder.add_edge("generate", "evaluate")
builder.add_conditional_edges("evaluate", route)
section_graph = builder.compile(name="rfp_response_section")


def ceo_review(h):
    """Use only a documented annual USD range. Unknown is not a waiver."""
    budget = h["metadata"].get("budget_range") or ""
    evidence = " ".join(
        line
        for item in h["workstreams"]
        for line in item["key_aspects"].get("evidence", [])
    )
    if "USD" not in budget.upper() or not re.search(
        r"annual contract value|valor anual|USD/año", evidence + " " + budget, re.I
    ):
        return None
    values = [
        int(v.replace(",", "").replace(".", ""))
        for v in re.findall(r"(?<![\d.,])\d+(?:[.,]\d{3})*(?![\d.,])", budget)
    ]
    if not values or re.search(r"\d\s*[kK]", budget):
        return None
    if min(values) > 50000:
        return True
    if max(values) <= 50000:
        return False
    return None


def process(key, h, report=lambda *args: None):
    validate(key, h)

    def section(item):
        dept = item["department_id"]
        ctx = assignment(h["metadata"], item)
        state = section_graph.invoke(
            {"ctx": ctx, "report": lambda *args: report(dept, *args)}
        )
        passed = state["result"]["overall_pass"]
        return dict(
            department_id=dept, trace=state["trace"],
            contact=item["contact"],
            draft_content=state["draft"],
            evaluation_results=state["result"],
            iterations=state["attempt"],
            needs_human_review=not passed,
            status="passed" if passed else REVIEW,
            open_questions=item["key_aspects"].get("open_questions", []),
        )

    with ThreadPoolExecutor(max_workers=4) as pool:
        sections = list(pool.map(section, h["workstreams"]))
    return dict(
        ticket_id=key,
        sections=sections, trace=sorted((e for s in sections for e in s.pop("trace")),key=lambda e:e["timestamp"]),
        needs_human_review=any(s["needs_human_review"] for s in sections),
        ceo_policy={
            "above_usd_per_year": 50000,
            "requires_ceo_by_estimate": ceo_review(h),
            "approver": "Mariana Restrepo",
            "check_in_part": 3,
        },
        budget_reference=h["metadata"].get("budget_range"),
    )
