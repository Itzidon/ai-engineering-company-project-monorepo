import os
from pathlib import Path

import pytest

from data.pipelines.rfp_intake.agents import classify, metadata, orchestrate, worker
from data.pipelines.rfp_intake.graph import graph


@pytest.mark.parametrize(
    "text,valid",
    [
        ("Pregunta sobre franquicias", False),
        ("RFP: concession for 3 resorts", True),
        ("Solicitamos propuesta de catering semanal", True),
        ("Factura por catering semanal", False),
    ],
)
def test_classifier(text, valid):
    assert classify(text)["valid"] is valid


def test_procurement():
    md = "Propuesta de catering semanal para 220 personas con menú estándar."
    meta = metadata(md)
    jobs = orchestrate(md, meta)
    assert "training" not in jobs
    result = worker("procurement", meta, jobs["procurement"])
    assert result["contact"] == "Lucía Fernández"
    assert "budget_range" in result["key_aspects"]["open_questions"]
    assert "220" in result["key_aspects"]["evidence"][0]


@pytest.mark.parametrize(
    "i,place,count", [(1, "Florida", 4), (2, "Medellín", 3), (3, None, 0)]
)
def test_official(i, place, count):
    if not os.getenv("RFP_SAMPLES"):
        pytest.skip("Define RFP_SAMPLES para probar los PDF oficiales")
    r = graph.invoke(
        dict(
            ticket_id=str(i),
            path=str(Path(os.environ["RFP_SAMPLES"]) / f"brasaland-request-{i}.pdf"),
        )
    )
    assert len(r["sections"]) == count
    if count:
        assert r["meta"]["location"] == place
        assert r["handoff"]["ticket_id"] == str(i)
        assert ("training" in r["meta"]["departments_needed"]) == (i == 1)
    else:
        assert "handoff" not in r and not r["decision"]["valid"]
