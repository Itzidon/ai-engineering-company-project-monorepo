from sqlalchemy.pool import StaticPool
from sqlmodel import Session, create_engine
from data.pipelines.rfp_intake.jobs import Ticket, RfpMetadata
from data.pipelines.rfp_response import jobs, workflow
import pytest


@pytest.mark.parametrize("fail", [False, True])
def test_round_trip(monkeypatch, fail):
    monkeypatch.setenv("RFP_RESPONSE_MODE", "rules")
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    monkeypatch.setattr(jobs, "get_engine", lambda: engine)
    for model in (RfpMetadata, Ticket):
        model.__table__.create(engine)
    if fail:
        monkeypatch.setattr(
            workflow, "generate", lambda *args: "Entrega en 5 días hábiles."
        )
    with Session(engine) as db:
        db.add(RfpMetadata(rfp_id="r"))
        t = Ticket(
            ticket_id="x",
            rfp_id="r",
            owner="1",
            status="analisis_completo",
            raw_pdf_path="missing.pdf",
            handoff={
                "ticket_id": "x",
                "summary": "Marca",
                "metadata": {
                    "service_type": "catering",
                    "departments_needed": ["marketing"],
                },
                "workstreams": [
                    {
                        "department_id": "marketing",
                        "contact": "Camila Ospina",
                        "key_aspects": {"task": "Marca"},
                    }
                ],
            },
        )
        db.add(t)
        args = jobs.claim(t)
        db.commit()
    jobs.run_response(*args)
    with Session(engine) as db:
        t = db.get(Ticket, "x")
        assert not t.error and t.handoff["summary"] == "Marca"
        assert t.status == (workflow.REVIEW if fail else workflow.CHECKING)
        section = t.handoff["part3"]["sections"][0]
        assert (
            section["draft_content"]
            and section["evaluation_results"]["overall_pass"] is not fail
        )
        assert not jobs.can_resume(t)
