from fastapi.testclient import TestClient
import pytest
from app.console import ConsoleCase, prepare
from app.loan_demo import app, discrepancies


@pytest.mark.parametrize(
    "name,variant,expected",
    [
        ("meena", "original", ["late_payment"]),
        ("meena", "missing_payment", []),
        ("meena", "late_payment", []),
        ("farida", "closed_loan", ["loan_closed"]),
        ("farida", "card_balance", ["card_balance"]),
        ("farida", "original", []),
    ],
)
def test_evidence_variants(name, variant, expected):
    assert [
        f["rule"]
        for f in discrepancies(prepare(ConsoleCase(persona=name, evidence=variant)))
    ] == expected


def test_console_contract(tmp_path, monkeypatch):
    monkeypatch.setenv("SPASHTA_RECORD", str(tmp_path / "audit.jsonl"))
    c = TestClient(app)
    assert "Loan test console" in c.get("/").text
    assert c.get("/applicant").status_code == 200
    result = c.post(
        "/api/console/review",
        json={"persona": "farida", "application": {"loan_tenure_months": 24}},
    )
    assert result.json()["decision"]["outcome"] == "approved"
    assert result.json()["model_inputs"]["loan_tenure_months"] == 24
    assert (
        c.post(
            "/api/console/review", json={"application": {"monthly_income": False}}
        ).status_code
        == 422
    )
    assert c.post("/api/console/service/bogus", json={}).status_code == 404
    assert (
        c.post(
            "/api/console/service/ticket-replay", json={"ticket": "../other"}
        ).status_code
        == 422
    )


def test_edit_complete_application(tmp_path, monkeypatch):
    monkeypatch.setenv("SPASHTA_RECORD", str(tmp_path / "audit.jsonl"))
    c = TestClient(app)
    raw = c.post("/api/console/editor-template", json={"persona": "meena"}).json()[
        "record"
    ]
    raw["application"]["monthly_income"] = 42000
    raw["bureau"]["enquiries"] = []
    raw["bureau"]["tradelines"][0]["dpd_bucket_12m"] = 0
    raw["statement"]["emi_debits"] = []
    raw["statement"]["avg_monthly_balance"] = 32000
    res = c.post("/api/console/application", json=raw)
    assert res.status_code == 200
    result = res.json()
    inputs = result["model_inputs"]
    assert inputs["enquiries_6m"] == inputs["max_dpd_12m"] == 0
    assert inputs["monthly_income"] == 42000 and inputs["avg_monthly_balance"] == 32000
    assert result["source_records"] == raw
    assert result["decision"]["outcome"] == "approved"
    raw["application"]["loan_tenure_months"] = 0
    assert c.post("/api/console/application", json=raw).status_code == 422


def test_editable_card_balance_case():
    result = TestClient(app).post(
        "/api/console/editor-template",
        json={"persona": "farida", "evidence": "card_balance"},
    )
    assert result.status_code == 200
    assert (
        result.json()["record"]["statement"]["card_statements"][0]["closing_balance"]
        == 5000
    )


def test_edit_identifiers(tmp_path, monkeypatch):
    monkeypatch.setenv("SPASHTA_RECORD", str(tmp_path / "audit.jsonl"))
    c = TestClient(app)
    raw = c.get("/api/console/fixture/meena").json()
    raw["applicant_id"] = "verified-id"
    assert c.post("/api/console/application", json=raw).status_code == 200
    raw["bureau"]["tradelines"].append(raw["bureau"]["tradelines"][0])
    assert c.post("/api/console/application", json=raw).status_code == 422
