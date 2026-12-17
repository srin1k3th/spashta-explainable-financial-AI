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
