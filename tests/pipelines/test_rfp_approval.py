import os
from pathlib import Path

import pytest
from sqlmodel import Session, create_engine

from data.pipelines.rfp_approval import flow as f
from data.pipelines.rfp_intake import jobs as intake
from data.pipelines.rfp_response import jobs


@pytest.fixture
def factory(tmp_path, monkeypatch, request):
    monkeypatch.setenv("RFP_CHECKPOINT", str(tmp_path / "check.sqlite"))
    monkeypatch.setenv("RFP_MODE", "rules")
    monkeypatch.setenv("RFP_RESPONSE_MODE", "rules")
    if os.getenv("RFP_TEST_POSTGRES") == "1":
        from sqlalchemy.schema import CreateSchema, DropSchema

        from services.database import get_engine

        base = get_engine()
        assert base.dialect.name == "postgresql"
        schema = "rfptest_" + intake.uid().replace("-", "")
        with base.begin() as conn:
            conn.execute(CreateSchema(schema))

        def cleanup():
            with base.begin() as conn:
                conn.execute(DropSchema(schema, cascade=True))

        request.addfinalizer(cleanup)
        engine = base.execution_options(schema_translate_map={None: schema})
    else:
        engine = create_engine(f"sqlite:///{tmp_path}/db.sqlite")
    for model in (intake.RfpMetadata, intake.Ticket, intake.DepartmentSection):
        model.__table__.create(engine)
    for m in (jobs, intake):
        monkeypatch.setattr(m, "get_engine", lambda: engine)

    def create(n=2):
        path = Path(__file__).parent / "fixtures" / f"approval-{n}.pdf"
        key = intake.uid()
        with Session(engine) as db:
            meta = intake.RfpMetadata()
            db.add(meta)
            db.flush()
            t = intake.Ticket(
                ticket_id=key, owner="1", rfp_id=meta.rfp_id, raw_pdf_path=str(path)
            )
            db.add(t)
            attempt = t.attempt
            db.commit()
            intake.run(key, attempt, str(path))
            db.refresh(t)
            assert t.status == "analisis_completo"
            args = jobs.claim(t)
            db.commit()
            jobs.run_response(*args)
            db.refresh(t)
            assert t.handoff.get("part3"), t.error
            db.expunge(t)
            return t

    create.engine = engine
    return create


def terms(amount=50000, cost=5):
    return f.Terms(
        annual_usd=amount,
        annual_cop=amount * 4000,
        cost=cost,
        price=8,
        source="Datos simulados del test",
    )


def state(t):
    return t.handoff["approval"]


def vote(t, d, action="approve", draft="", note=""):
    a = f.Decision(
        token=state(t)["items"][d]["token"], action=action, note=note, draft=draft
    )
    f.decide(t, d, a, d)
    return a


@pytest.mark.parametrize("n", [1, 2])
def test_e2e(factory, n):
    t = factory(n)
    f.begin(t, terms(60000 if n == 1 else 50000), "1")
    assert t.status == f.WAIT
    with Session(factory.engine) as db:
        db.add(t)
        db.commit()
        db.refresh(t)
        db.expunge(t)
    a = vote(t, "operaciones")
    assert state(t)["items"]["marketing"]["approval_status"] == "pendiente"
    with pytest.raises(ValueError):
        f.decide(t, "operaciones", a, "x")
    vote(t, "marketing")
    vote(t, "procurement")
    if n == 1:
        vote(t, "training")
        assert t.status == f.WAIT and "document" not in state(t)
        vote(t, "ceo")
    assert t.status == f.DONE
    with Session(factory.engine) as db:
        db.add(t)
        db.commit()
        db.refresh(t)
        c = state(t)
        assert len(c["document"]["sections"]) == (4 if n == 1 else 3)
        assert all(
            set(e) == {"agent", "input", "output", "timestamp"} for e in c["trace"]
        )
        print(c["document"]["markdown"])


def test_arbitration(factory):
    t = factory()
    f.begin(t, terms(cost=9), "1")
    assert "cost-vs-feasibility" in state(t)["conflicts"]
    with pytest.raises(ValueError):
        vote(t, "operaciones")
    f.begin(t, terms(), "1")
    vote(t, "marketing", "reject", note="Cambiar plazo")
    s = state(t)["items"]["marketing"]
    vote(t, "marketing", "revise", s["draft_content"].replace("10 días", "5 días"))
    assert "setup-sla-breach" in state(t)["conflicts"]


def test_limit_and_isolation(factory):
    t, b = factory(), factory()
    for x in (t, b):
        f.begin(x, terms(), "1")
    vote(b, "marketing")
    for i in range(f.LIMIT):
        vote(t, "marketing", "request_changes", note="Aclarar")
        vote(
            t,
            "marketing",
            "revise",
            state(t)["items"]["marketing"]["draft_content"] + " Gracias.",
        )
    vote(t, "marketing", "reject", note="Revisar")
    with pytest.raises(ValueError):
        vote(t, "marketing", "revise", "Nuevo texto")
    assert state(b)["items"]["marketing"]["approval_status"] == "aprobado"


def test_ceo_rejection(factory):
    t = factory(1)
    f.begin(t, terms(), "1")
    for d in list(state(t)["items"]):
        vote(t, d)
    vote(t, "ceo", "reject", note="Ajustar oferta")
    assert (
        t.status == f.WAIT
        and state(t)["items"]["marketing"]["approval_status"] == "rechazado"
    )


def test_pdf_upload_to_document(factory, monkeypatch, tmp_path):
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from services.database import get_db
    from services.routers import rfp

    def session():
        with Session(factory.engine) as db:
            yield db

    app = FastAPI()
    app.include_router(rfp.router)
    app.dependency_overrides[get_db] = session
    from services.api.auth import security, storage

    monkeypatch.setenv("JWT_SECRET_KEY", intake.uid())
    monkeypatch.setenv("AUTH_DB_PATH", str(tmp_path / "users.json"))

    def login(i):
        client.headers["Authorization"] = "Bearer " + security.create_access_token(
            int(i)
        )

    for i, d in enumerate(f.NAMES, 1):
        storage.create_user(d + "@example.invalid", "unused")
        monkeypatch.setenv("RFP_ID_" + d.upper(), str(i))
    monkeypatch.setattr(rfp, "ROOT", tmp_path)
    monkeypatch.setattr(intake, "ROOT", tmp_path)
    pdf = Path(__file__).parent / "fixtures" / "approval-1.pdf"
    with TestClient(app) as client:
        url = "/api/rfps"
        assert client.get(url + "/approval/inbox").status_code == 401
        login(1)
        res = client.post(
            url, files={"file": ("sunset.pdf", pdf.read_bytes(), "application/pdf")}
        )
        assert res.status_code == 202 and res.json()["status"] == "analizando"
        key = url + "/" + res.json()["ticket_id"]
        assert client.get(key).json()["status"] == "analisis_completo"
        assert client.post(key + "/response").json()["status"] == "generando_borrador"
        assert client.get(key).json()["status"] == f.CHECKING
        start = client.post(key + "/approval", json=terms(60000).model_dump())
        assert start.status_code == 200, start.text
        assert (
            client.post(
                key + "/approval/operaciones/resume",
                json={"action": "approve", "token": "x"},
            ).status_code
            == 403
        )
        for d in ["operaciones", "procurement", "training", "marketing", "ceo"]:
            login(os.environ["RFP_ID_" + d.upper()])
            row = client.get(url + "/approval/inbox").json()[0]
            assert row["status"] == f.WAIT
            token = row["handoff"]["approval"]["items"][d]["token"]
            result = client.post(
                key + "/approval/" + d + "/resume",
                json={"action": "approve", "token": token},
            )
            assert result.status_code == 200, result.text
        login(1)
        final = client.get(key).json()
        assert final["status"] == f.DONE
        events = final["handoff"]["approval"]["trace"]
        names = [e["agent"] for e in events]

        assert names[:3] == [
            "markdown", "classifier", "orchestrator"
        ]

        assert names.count("worker") == 4

        assert names.index("synthesizer") < names.index("generate")

        assert names.count("human_signoff.resume") == 5

        assert names[-1] == "synthesize"

        for node in ("generate", "evaluate"):
            assert {
                e["input"]["ctx"]
                for e in events
                if e["agent"] == node
            } == {
                "marketing",
                "operaciones",
                "procurement",
                "training"
            }

        doc = final["handoff"]["approval"]["document"]
        assert len(doc["sections"]) == 4 and "Sunset Bay" in doc["markdown"]
        assert "Precio pendiente" not in doc["markdown"]
        print(doc["markdown"])


def test_sse_real_pdf(factory, monkeypatch, tmp_path):
    import json
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from services.database import get_db
    from services.routers import rfp
    from services.api.auth import security, storage
    from services import rfp_events

    def session():
        with Session(factory.engine) as db:
            yield db

    app = FastAPI()
    app.include_router(rfp.router)
    app.dependency_overrides[get_db] = session

    monkeypatch.setenv("JWT_SECRET_KEY", intake.uid())
    monkeypatch.setenv("AUTH_DB_PATH", str(tmp_path / "users.json"))
    monkeypatch.setenv("RFP_MODE", "rules")
    monkeypatch.setenv("RFP_ID_MARKETING", "1")

    storage.create_user(
        "marketing@example.invalid",
        "unused"
    )

    monkeypatch.setattr(rfp, "ROOT", tmp_path)
    monkeypatch.setattr(intake, "ROOT", tmp_path)

    journal = rfp_events.Journal()

    monkeypatch.setattr(intake, "journal", journal)
    monkeypatch.setattr(rfp_events, "journal", journal)

    pdf = Path(__file__).parent / "fixtures" / "approval-1.pdf"

    assert pdf.exists()

    with TestClient(app) as client:
        token = security.create_access_token(1)

        client.headers["Authorization"] = "Bearer " + token

        response = client.post(
            "/api/rfps",
            files={
                "file": (
                    "sunset.pdf",
                    pdf.read_bytes(),
                    "application/pdf"
                )
            }
        )

        assert response.status_code == 202, response.text

        ticket_id = response.json()["ticket_id"]

        result = client.get("/api/rfps/" + ticket_id)

        assert result.status_code == 200
        assert result.json()["status"] == "analisis_completo"

        assert len(journal.events) == 1

        payload = json.loads(journal.events[0][3])

        assert payload["ticket_id"] == ticket_id
        assert payload["status"] == "analyzing"
        assert payload["rfp_id"]
        assert "client_name" in payload
        assert "location" in payload
        assert "service_type" in payload
        assert "created_at" in payload

        print("\n✅ PDF procesado correctamente")
        print("✅ Autenticación JWT correcta")
        print("✅ Notificación automática generada")
        print("✅ Sin eventos duplicados")
        print("\nevent: rfp_ticket_created")
        print("data:", json.dumps(
            payload,
            indent=2,
            ensure_ascii=False
        ))
