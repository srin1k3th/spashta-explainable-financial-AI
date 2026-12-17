"""Pass checks for L-core Task 1: the Loans contract, schema and mocks."""
import copy
import json
from pathlib import Path

import pytest

from loans.core import contract, features
from loans.core.schema import load_schema

ROOT = Path(__file__).resolve().parents[2]
MOCKS = ROOT / "loans" / "core" / "mocks"


def test_schema_has_19_inputs_in_5_groups():
    s = load_schema()
    names = s.input_names
    assert len(names) == 19
    assert len(set(names)) == 19
    assert set(s.groups) == {"credit_history", "income_work", "bank_statement", "loan_ask", "profile"}
    in_groups = [f for g in s.groups.values() for f in g]
    assert sorted(in_groups) == sorted(names), "every input in exactly one group"


def test_sensitive_and_protected_fields():
    s = load_schema()
    assert set(s.sensitive) == {"occupation", "age", "city_tier", "region_cluster"}
    assert "gender" not in s.input_names
    assert s.protected["gender"]["model_input"] is False
    # sensitive fields are never actionable
    assert not set(s.sensitive) & set(s.actionable)


def test_foir_is_derived_from_the_schema_formula():
    s = load_schema()
    # Hand-worked: ₹1,50,000 over 24 months at 16% APR -> EMI 7,344.42; existing EMIs 3,000; income 30,000
    emi = features.emi(150000, 24, s.constants["new_loan_apr"])
    assert emi == pytest.approx(7344.42, abs=0.5)
    applicant = json.loads((MOCKS / "applicant_meena.json").read_text(encoding="utf-8"))
    row = features.to_model_row(applicant)
    assert set(row) == set(s.input_names)
    expected = (features.existing_emi_total(applicant) + features.emi(
        row["loan_amount"], row["loan_tenure_months"], s.constants["new_loan_apr"])) / row["monthly_income"]
    assert row["foir_after_loan"] == pytest.approx(expected)


def test_rederive_backs_out_existing_emis():
    applicant = json.loads((MOCKS / "applicant_meena.json").read_text(encoding="utf-8"))
    row = features.to_model_row(applicant)
    changed = dict(row, loan_amount=row["loan_amount"] * 0.5)
    new = features.rederive(row, changed)
    applicant2 = copy.deepcopy(applicant)
    applicant2["application"]["loan_amount"] = row["loan_amount"] * 0.5
    assert new["foir_after_loan"] == pytest.approx(features.to_model_row(applicant2)["foir_after_loan"])


def test_meena_bureau_fields_come_from_tradelines():
    applicant = json.loads((MOCKS / "applicant_meena.json").read_text(encoding="utf-8"))
    row = features.to_model_row(applicant)
    assert row["max_dpd_12m"] == 3  # the stale 61-90 DPD on her repaid gold loan
    assert row["active_loans"] == 1


def test_encode_round_trip():
    s = load_schema()
    applicant = json.loads((MOCKS / "applicant_meena.json").read_text(encoding="utf-8"))
    row = features.to_model_row(applicant)
    X = features.encode([row])
    assert X.shape == (1, 19)
    back = features.decode(X)[0]
    assert back["occupation"] == "home_based"
    assert back["region_cluster"] == row["region_cluster"]
    for name in s.input_names:
        if s.feature(name)["type"] in ("numeric", "ordinal"):
            assert back[name] == pytest.approx(row[name])


@pytest.mark.parametrize("name", ["decision_meena.json", "decision_farida.json"])
def test_mocks_validate(name):
    d = json.loads((MOCKS / name).read_text(encoding="utf-8"))
    assert contract.validate_decision(d) == []


def _meena():
    return json.loads((MOCKS / "decision_meena.json").read_text(encoding="utf-8"))


def test_rejects_sensitive_reason():
    d = _meena()
    d["reasons"][0]["feature"] = "occupation"
    assert any("sensitive" in e for e in contract.validate_decision(d))


def test_rejects_more_than_3_reasons():
    d = _meena()
    d["reasons"] = d["reasons"] + d["reasons"] + d["reasons"]
    assert any("at most 3" in e for e in contract.validate_decision(d))


@pytest.mark.parametrize("word", ["fair", "clean", "verified", "proves", "guaranteed"])
def test_rejects_banned_words(word):
    d = _meena()
    d["flags"] = [f"this model is {word}"]
    assert any("banned" in e for e in contract.validate_decision(d))


def test_rejects_fix_touching_sensitive_or_more_than_2_fields():
    d = _meena()
    d["fix"]["changes"] = [{"field": "age", "from": 41, "to": 45}]
    assert any("sensitive" in e for e in contract.validate_decision(d))
    d = _meena()
    d["fix"]["changes"] = [{"field": f, "from": 1, "to": 2} for f in ("loan_amount", "loan_tenure_months", "enquiries_6m")]
    assert any("at most 2" in e for e in contract.validate_decision(d))


def test_rejects_submitted_correction_packet_and_wrong_outcome():
    d = _meena()
    d["correction_packet"]["draft"] = False
    assert any("draft" in e for e in contract.validate_decision(d))
    d = _meena()
    d["outcome"] = "approved"
    assert any("outcome" in e for e in contract.validate_decision(d))
