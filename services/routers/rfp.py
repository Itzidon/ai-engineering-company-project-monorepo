from data.pipelines.rfp_response.jobs import claim, run_response, can_resume
from datetime import timedelta

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, UploadFile
from services.api.auth.security import get_current_user
from services.database import get_db
from sqlmodel import Session, select

from data.pipelines.rfp_intake.jobs import ROOT, RfpMetadata, Ticket, now, run, uid

router = APIRouter(prefix="/api/rfps", tags=["RFP"])


def owner(user=Depends(get_current_user)):
    return str(user["id"])


def view(t):
    return dict(
        ticket_id=t.ticket_id,
        status=t.status,
        reason=t.reason,
        error=t.error,
        handoff=t.handoff,
        retry_response=can_resume(t),
        retryable=t.status == "analizando"
        and bool(t.error or now() - t.updated_at > timedelta(minutes=10)),
    )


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
    db: Session = Depends(get_db),
    user=Depends(owner),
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
def recent(db: Session = Depends(get_db), user=Depends(owner)):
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
def status(key: str, db: Session = Depends(get_db), user=Depends(owner)):
    return view(lookup(db, key, user))


@router.post("/{key}/retry", status_code=202)
def retry(
    key: str, bg: BackgroundTasks, db: Session = Depends(get_db), user=Depends(owner)
):
    t = lookup(db, key, user, True)
    if not view(t)["retryable"]:
        raise HTTPException(409, "Reintento no disponible")
    t.attempt = uid()
    t.error = ""
    t.updated_at = now()
    return enqueue(db, t, bg)


@router.post("/{key}/response", status_code=202)
def start_response(
    key: str, bg: BackgroundTasks, db: Session = Depends(get_db), user=Depends(owner)
):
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
