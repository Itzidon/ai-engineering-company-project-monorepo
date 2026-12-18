from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from sqlmodel import Session, select

from data.pipelines.rfp_approval import flow
from data.pipelines.rfp_intake.jobs import ROOT, RfpMetadata, Ticket, now, run, uid
from data.pipelines.rfp_response.jobs import can_resume, claim, run_response
from services.api.auth.security import get_current_user
from services.database import get_db
from services import rfp_events
from services.api.auth.security import oauth2_scheme
from jose import jwt

router = APIRouter(prefix="/api/rfps", tags=["RFP"])


AUTH_DEP = Depends(get_current_user)
DB_DEP = Depends(get_db)


def stream_identity(user=AUTH_DEP, token=Depends(oauth2_scheme)):
    # The existing authentication dependency validates the JWT.
    key = str(user["id"])
    claims = jwt.get_unverified_claims(token)
    return (
        key,
        "marketing" in flow.roles(key),
        float(claims["exp"]),
    )


rfp_events.register(router, stream_identity)


def owner(user=AUTH_DEP):
    return str(user["id"])


USER_DEP = Depends(owner)


def view(t):
    return {
        "ticket_id": t.ticket_id,
        "status": t.status,
        "reason": t.reason,
        "error": t.error,
        "handoff": t.handoff,
        "retry_response": can_resume(t),
        "retryable": t.status == "analizando"
        and bool(t.error or now() - t.updated_at > timedelta(minutes=10)),
    }


def enqueue(db, t, bg):
    args = (t.ticket_id, t.attempt, t.raw_pdf_path)
    response = view(t)
    db.add(t)
    db.commit()
    bg.add_task(run, *args)
    return response


@router.post("", status_code=202)
def upload(
    file: UploadFile,
    bg: BackgroundTasks,
    db: Session = DB_DEP,
    user=USER_DEP,
):
    data = file.file.read(10 * 1024 * 1024 + 1)
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(413, "Máximo 10 MB")
    if (
        not (file.filename or "").lower().endswith(".pdf")
        or not data.startswith(b"%PDF-")
        or b"%%EOF" not in data[-2048:]
    ):
        raise HTTPException(415, "Se requiere un PDF válido")
    key = uid()
    path = f"data/raw/{key}.pdf"
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    meta = RfpMetadata()
    db.add(meta)
    db.flush()
    try:
        target.write_bytes(data)
        return enqueue(
            db,
            Ticket(ticket_id=key, rfp_id=meta.rfp_id, owner=user, raw_pdf_path=path),
            bg,
        )
    except Exception:
        target.unlink(missing_ok=True)
        raise


@router.get("")
def recent(db: Session = DB_DEP, user=USER_DEP):
    return [
        view(t)
        for t in db.exec(
            select(Ticket)
            .where(Ticket.owner == user)
            .order_by(Ticket.created_at.desc())
            .limit(20)
        )
    ]


def lookup(db, key, user, lock=False):
    t = db.get(Ticket, key, with_for_update=lock)
    if not t or t.owner != user:
        raise HTTPException(404, "Ticket no encontrado")
    return t


@router.get("/{key}")
def status(key: str, db: Session = DB_DEP, user=USER_DEP):
    return view(lookup(db, key, user))


@router.post("/{key}/retry", status_code=202)
def retry(key: str, bg: BackgroundTasks, db: Session = DB_DEP, user=USER_DEP):
    t = lookup(db, key, user, True)
    if not view(t)["retryable"]:
        raise HTTPException(409, "Reintento no disponible")
    t.attempt = uid()
    t.error = ""
    t.updated_at = now()
    return enqueue(db, t, bg)


@router.post("/{key}/response", status_code=202)
def start_response(key: str, bg: BackgroundTasks, db: Session = DB_DEP, user=USER_DEP):
    t = lookup(db, key, user, True)
    try:
        args = claim(t)
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        raise HTTPException(
            409, "Se necesita un análisis completo y disponible."
        ) from exc
    response = view(t)
    db.commit()
    bg.add_task(run_response, *args)
    return response


def approval_view(t, user):
    from data.pipelines.rfp_approval.flow import NAMES, roles

    allowed = roles(user)
    data = view(t)
    data.update(roles=allowed, names=NAMES)
    return data


@router.get("/approval/inbox")
def inbox(db: Session = DB_DEP, user=USER_DEP):
    from data.pipelines.rfp_approval.flow import CHECKING, DONE, REVIEW, WAIT, roles

    allowed = roles(user)
    if not allowed:
        return []
    candidates = db.exec(
        select(Ticket)
        .where(Ticket.status.in_([CHECKING, REVIEW, WAIT, DONE]))
        .order_by(Ticket.updated_at.desc())
    )
    return [
        approval_view(t, user)
        for t in candidates
        if (t.handoff or {}).get("part3")
        and (
            "marketing" in allowed
            or allowed[0] in t.handoff.get("approval", {}).get("items", {})
        )
    ]


def apply_approval(db, key, user, d, fn, *args):
    if d not in flow.roles(user):
        raise HTTPException(403, "Firma no autorizada para esta cuenta")
    t = db.get(Ticket, key, with_for_update=True)
    if not t:
        raise HTTPException(404, "Ticket no encontrado")
    try:
        fn(t, *args, user)
        data = approval_view(t, user)
        db.commit()
        return data
    except (ValueError, TypeError, KeyError) as exc:
        db.rollback()
        raise HTTPException(409, str(exc)) from exc


@router.post("/{key}/approval")
def begin_review(key: str, terms: flow.Terms, db: Session = DB_DEP, user=USER_DEP):
    return apply_approval(db, key, user, "marketing", flow.begin, terms)


@router.post("/{key}/approval/{department}/resume")
def resume_review(
    key: str,
    department: str,
    decision: flow.Decision,
    db: Session = DB_DEP,
    user=USER_DEP,
):
    return apply_approval(db, key, user, department, flow.decide, department, decision)
