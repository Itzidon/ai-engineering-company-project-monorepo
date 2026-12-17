from threading import Barrier
import pytest
from data.pipelines.rfp_intake.jobs import Ticket
from data.pipelines.rfp_response import workflow as flow, evaluators as ev
from data.pipelines.rfp_response.generators import generate, assignment
from data.pipelines.rfp_response.jobs import claim


@pytest.fixture
def payload(monkeypatch):
    monkeypatch.setenv("RFP_RESPONSE_MODE", "rules")
    return {
        "ticket_id": "demo",
        "summary": "Catering para la oficina",
        "metadata": {
            "client_name": "Andes Tech Solutions",
            "location": "Medellín",
            "service_type": "catering semanal",
            "scope": ["220 personas con menú estándar por un año"],
            "departments_needed": ["marketing", "operaciones", "procurement"],
        },
        "workstreams": [
            {
                "department_id": d,
                "contact": name,
                "key_aspects": {
                    "task": task,
                    "evidence": [],
                    "open_questions": ["budget_range"],
                },
            }
            for d, name, task in [
                ("marketing", "Camila Ospina", "Marca"),
                ("operaciones", "Felipe Guerrero", "Confirmar cocina"),
                ("procurement", "Lucía Fernández", "Cotizar insumos"),
            ]
        ],
    }


def context(payload, i=1):
    return assignment(payload["metadata"], payload["workstreams"][i])


def test_generator(payload):
    ctx = context(payload)
    text = generate(ctx, "", "")
    assert "220 personas" in text and "Medellín" in text
    assert ev.evaluate(text, ctx)["overall_pass"]


def test_compliance_sla(payload):
    ctx = context(payload)
    text = generate(ctx, "", "").replace("10 días hábiles", "5 días hábiles")
    r = ev.evaluate(text, ctx)
    assert (
        not r["compliance"]["pass"]
        and "setup-sla-breach" in r["compliance"]["rule_ids"]
    )
    assert "10 días hábiles" in r["feedback_for_generator"]


@pytest.mark.parametrize(
    "old,new,rule",
    [
        ("calidad consistente", "", "pillars"),
        ("30 días", "15 días", "validity"),
        ("COP y USD", "USD", "dual-currency"),
        ("marca", "marca Burger King", "competitors"),
        ("CEO", "dirección", "ceo-threshold"),
        ("220 personas", "500 personas", "source-numbers"),
    ],
)
def test_policy(payload, old, new, rule):
    ctx = context(payload, 0)
    assert (
        rule in ev.compliance(generate(ctx, "", "").replace(old, new), ctx)["rule_ids"]
    )


def test_relevance(payload):
    r = ev.evaluate("Una propuesta para cualquiera.", context(payload))
    assert not r["relevance"]["pass"] and "cocina" in r["relevance"]["missing_aspects"]


def test_readability():
    assert not ev.readability("texto " * 80)["pass"]


@pytest.mark.parametrize("persistent", [True, False])
def test_feedback_loop(monkeypatch, payload, persistent):
    calls = []

    def draft(ctx, previous, feedback):
        content = generate(ctx, previous, feedback)
        if ctx["department"] == "operaciones":
            calls.append((previous, feedback))
            if persistent or not feedback:
                return content.replace("10 días hábiles", "5 días hábiles")
        return content

    monkeypatch.setattr(flow, "generate", draft)
    h = flow.process("demo", payload)
    assert [s["iterations"] for s in h["sections"]] == [1, 3 if persistent else 2, 1]
    assert "5 días" in calls[1][0] and "10 días" in calls[1][1]
    assert h["needs_human_review"] is persistent
    section = h["sections"][1]
    assert section["needs_human_review"] is persistent
    assert section["evaluation_results"]["overall_pass"] is not persistent
    assert ("5 días hábiles" in section["draft_content"]) is persistent


def test_concurrency(monkeypatch, payload):
    sections = Barrier(3, timeout=5)
    checks = Barrier(3, timeout=5)

    def draft(*args):
        sections.wait()
        return generate(*args)

    monkeypatch.setattr(flow, "generate", draft)

    def decorate(fn):
        def concurrent(*args):
            checks.wait()
            return fn(*args)

        return concurrent

    for name in ("readability", "compliance", "relevance"):
        monkeypatch.setattr(ev, name, decorate(getattr(ev, name)))
    assert not flow.process("demo", payload)["needs_human_review"]


def test_entry(payload):
    t = Ticket(
        ticket_id="demo",
        owner="user",
        rfp_id="r",
        raw_pdf_path="absent.pdf",
        status="descartado",
        handoff=payload,
    )
    with pytest.raises(ValueError):
        claim(t)
    t.status = "analisis_completo"
    assert claim(t)[0] == "demo" and t.status == flow.WRITING
    with pytest.raises(ValueError):
        claim(t)
    with pytest.raises(ValueError):
        flow.process("different", payload)


@pytest.mark.parametrize(
    "budget,expected",
    [
        ("$60,000–$75,000 USD", True),
        ("50.000 USD", False),
        ("45000-65000 USD", None),
        (None, None),
    ],
)
def test_ceo_estimate(payload, budget, expected):
    payload["metadata"]["budget_range"] = budget
    payload["workstreams"][0]["key_aspects"]["evidence"] = [
        "Estimated annual contract value"
    ]
    assert flow.ceo_review(payload) is expected


def test_marketing_task_is_not_customer_evidence(payload):
    payload["workstreams"][0]["key_aspects"]["task"] = "Concretar marca, exclusividad y validez"
    ctx = context(payload, 0)
    text = generate(ctx, "", "")
    assert "menú estándar" in text
    assert "ambas marcas" not in text
    assert "exclusividad" not in text
    assert ev.evaluate(text, ctx)["overall_pass"]
    assert not ev.relevance(text + " Ambas marcas tendrán exclusividad.", ctx)["pass"]


def test_marketing_requested_brand(payload):
    payload["workstreams"][0]["key_aspects"]["evidence"] = ["Co-branded concession with exclusivity"]
    ctx = context(payload, 0)
    text = generate(ctx, "", "")
    assert "ambas marcas" in text
    assert "exclusividad" in text
    assert ev.evaluate(text, ctx)["overall_pass"]


def test_resorts(payload):
    payload["metadata"]["scope"] = ["3 resort properties"]
    assert "3 resorts." in generate(context(payload), "", "")


@pytest.mark.parametrize("plazo,ok", [
    ("dos jornadas laborales", False),
    ("una jornada laboral", False),
    ("9 jornadas laborables", False),
    ("menos de diez días hábiles", False),
    ("diez jornadas laborales", True),
    ("10 jornadas hábiles", True),
    ("doce jornadas laborales", True),
])
def test_plazos_es(payload, plazo, ok):
    ctx = context(payload)
    text = generate(ctx, "", "").replace(
        "al menos 10 días hábiles", plazo
    )
    result = ev.evaluate(text, ctx)

    # La regla de origen exige además respaldo para cifras distintas de 10.
    assert result["overall_pass"] is (ok and plazo != "doce jornadas laborales")
    assert ("setup-sla-breach" in result["compliance"]["rule_ids"]) is not ok
