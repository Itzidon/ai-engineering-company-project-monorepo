"""Registro de ejecuciones del agente."""

import json
from time import perf_counter
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from services.agent.graph import agent_graph
from services.agent.guardrails import (
    classify_input, guard_response, validate_answer, REJECTION
)

TRACE_DIR = Path("data/eval/agent_traces")


def run_agent(question: str):
    started = perf_counter()
    run_id = str(uuid4())

    config = {
        "configurable": {
            "thread_id": run_id
        }
    }

    trace = {
        "run_id": run_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "question": question,
        "steps": [],
        "status": "running",
    }

    decision = classify_input(question)
    if decision != "domain":
        trace["question"] = "[guarded]"
        trace["answer"] = guard_response(question, decision)
        trace["status"] = "completed"
        trace["guardrail_blocked"] = True
        trace["steps"] = [{"node": "input_guard", "output": {"decision": decision}}]
        trace["total_duration_ms"] = round((perf_counter() - started) * 1000, 3)
        return trace

    TRACE_DIR.mkdir(parents=True, exist_ok=True)

    try:
        for event in agent_graph.stream(
            {"question": question},
            config=config,
            stream_mode="updates",
        ):
            for node, output in event.items():
                trace["steps"].append({
                    "node": node,
                    "output": output,
                })

        state = agent_graph.get_state(config)

        raw_answer = state.values.get("answer", "")
        trace["answer"] = validate_answer(raw_answer)
        trace["guardrail_blocked"] = (
            raw_answer != trace["answer"]
            or trace["answer"] == REJECTION
            or trace["answer"].startswith("No puedo devolver una respuesta valida.")
        )
        trace["status"] = "completed"

        trace['total_duration_ms'] = round(
            (perf_counter() - started) * 1000, 3
        )

        return trace

    except Exception as exc:
        trace["status"] = "failed"
        trace["error"] = type(exc).__name__
        raise

    finally:
        path = TRACE_DIR / f"{run_id}.json"

        # Privacy: persist operational metadata only.
        safe_trace = {
            key: trace[key]
            for key in (
                "run_id",
                "timestamp",
                "status",
                "total_duration_ms",
                "error",
            )
            if key in trace
        }

        safe_trace["step_count"] = len(trace.get("steps", []))

        path.write_text(
            json.dumps(
                safe_trace,
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
