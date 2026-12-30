import logging
from threading import Lock
from datetime import timedelta
from sqlmodel import Session
from services.database import get_engine
from ..rfp_intake.jobs import Ticket, uid, now
from .workflow import validate, process, CHECKING, WRITING, REVIEW


def can_resume(t):
    return (
        t.status in (WRITING, CHECKING)
        and not (t.handoff or {}).get("part3")
        and bool(t.error or now() - t.updated_at > timedelta(minutes=15))
    )


def claim(t):
    if t.status != "analisis_completo" and not can_resume(t):
        raise ValueError("Ticket no disponible para generación")
    validate(t.ticket_id, t.handoff)
    t.attempt = uid()
    t.status = WRITING
    t.updated_at = now()
    t.error = ""
    t.handoff = {**t.handoff, "progress": {}}
    return (t.ticket_id, t.attempt, t.handoff)


def run_response(key, attempt, h):
    # Serialize only short database updates. No Session crosses worker threads.
    lock = Lock()

    def update(status, **fields):
        with lock, Session(get_engine()) as db:
            t = db.get(Ticket, key, with_for_update=True)
            if not t or t.attempt != attempt or t.handoff.get("part3"):
                raise RuntimeError("Superseded run")
            if "item" in fields:
                dept, entry = fields.pop("item")
                progress = t.handoff["progress"]
                prior = progress.get(dept, {})
                if entry["phase"] == WRITING and prior.get("evaluation_results"):
                    entry["previous_feedback"] = prior["evaluation_results"][
                        "feedback_for_generator"
                    ]
                fields["progress"] = {**progress, dept: entry}
                if t.status == CHECKING:
                    status = CHECKING
            t.status = status
            t.updated_at = now()
            t.handoff = {**t.handoff, **fields}
            db.commit()

    def report(dept, phase, n, draft, result):
        update(
            phase,
            item=(
                dept,
                dict(
                    phase=phase,
                    iteration=n,
                    draft_content=draft,
                    evaluation_results=result,
                ),
            ),
        )

    try:
        payload = process(key, h, report)
        update(REVIEW if payload["needs_human_review"] else CHECKING, part3=payload)
    except Exception as exc:
        logging.getLogger(__name__).error(
            "Response %s failed (%s)", key, type(exc).__name__
        )
        with Session(get_engine()) as db:
            t = db.get(Ticket, key, with_for_update=True)
            if t and t.attempt == attempt and not t.handoff.get("part3"):
                t.error = (
                    "Generación interrumpida. Revisa la configuración y reintenta."
                )
                t.updated_at = now()
                db.commit()
