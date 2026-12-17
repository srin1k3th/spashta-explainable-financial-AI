from copy import deepcopy
from fastapi.testclient import TestClient
from loans.data.checks import persona
from app.loan_demo import app, discrepancies


def test_same_loan_same_month_required():
    meena = persona("meena")
    assert [s["rule"] for s in discrepancies(meena)] == ["late_payment"]
    a = deepcopy(meena)
    a["statement"]["emi_debits"] = [
        d for d in a["statement"]["emi_debits"] if d["month"] != "2026-03"
    ]
    assert not list(discrepancies(a))
    assert not list(discrepancies(persona("farida")))
    conflicting = deepcopy(meena)
    conflicting["statement"]["emi_debits"][0]["on_time"] = False
    assert not list(discrepancies(conflicting))


def test_decision_and_custom_terms(tmp_path, monkeypatch):
    monkeypatch.setenv("SPASHTA_RECORD", str(tmp_path / "audit.jsonl"))
    client = TestClient(app)
    result = client.post("/api/review", json={"persona": "meena"}).json()
    d = result["decision"]
    assert d["outcome"] == "denied"
    assert d["error_suspects"][0]["redecision"]["outcome"] == "approved"
    assert d["correction_packet"]["draft"]
    assert client.get("/api/replay/" + d["record_hash"]).json()["matches"]
    farida = client.post(
        "/api/review", json={"persona": "farida", "amount": 300000, "months": 12}
    ).json()
    assert not farida["decision"]["error_suspects"]
    assert farida["scenarios"] and farida["decision"]["fix"]
    change = farida["decision"]["fix"]["changes"]
    inputs = {"persona": "farida", "amount": 300000, "months": 12}
    for c in change:
        inputs[
            {"loan_amount": "amount", "loan_tenure_months": "months"}[c["field"]]
        ] = c["to"]
    assert (
        client.post("/api/review", json=inputs).json()["decision"]["outcome"]
        == "approved"
    )
    assert (
        client.post("/api/review", json={"persona": "farida", "months": 0}).status_code
        == 422
    )
    assert (
        client.post(
            "/api/review", json={"persona": "farida", "months": 6, "amount": 1000000}
        ).json()["detail"]
        == "instalment_range"
    )


def test_saved_examples_do_not_require_model_or_audit(tmp_path, monkeypatch):
    from loans.core.contract import validate_decision
    monkeypatch.setenv("SPASHTA_RECORD", str(tmp_path / "unused"))
    client = TestClient(app)
    for name in ("meena", "farida"):
        example = client.get(f"/api/examples/{name}").json()
        assert example["saved_example"] and not example["decision"]["record_hash"]
        assert not validate_decision(example["decision"])
    assert not (tmp_path / "unused").exists()
