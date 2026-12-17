"""Offline H3 checks. Only the explicit build command trains a model."""
import pytest

from loans.core.contract import validate_applicant
from loans.core.features import to_model_row
from loans.core.schema import load_schema
from loans.data import checks, train
from loans.data.api import OUT


def test_personas():
    meena, farida = checks.persona("meena"), checks.persona("farida")
    for a in [meena, farida]:
        assert not validate_applicant(a)
        assert "synthetic applicant" in a["display_name"]
        assert not a.get("mock")
    row = to_model_row(meena)
    assert (row["age"], row["occupation"], row["loan_amount"]) == (41, "home_based", 150000)
    assert row["max_dpd_12m"] == 3
    assert to_model_row(checks.corrected(meena)) == dict(row, max_dpd_12m=0.)
    assert to_model_row(meena) == row
    f = to_model_row(farida)
    assert (f["age"], f["city_tier"], f["occupation"]) == (35, 3, "salaried")
    assert f["foir_after_loan"] > .6 and not f["max_dpd_12m"]


def test_m1_pipeline():
    pipe = train.pipeline()
    names = load_schema().input_names
    assert len(names) == 19 and "gender" not in names
    assert {names[i] for i in pipe[0].transformers[0][2]} == {
        "income_proof", "region_cluster", "occupation"}
    assert pipe[-1].random_state == 42


@pytest.mark.skipif(not (OUT / "m1_meta.json").exists(), reason="Run loans.data.generate and loans.data.train")
def test_h3():
    result = checks.check()
    print(result)
    assert result["hash_ok"]
    assert result["parity"] < 1e-5
    assert result["approval_calib"] == pytest.approx(.55, abs=.001)
    assert .5 < result["auc"] <= 1
    assert .52 <= result["approval_test"] <= .58
    assert result["top"] == "max_dpd_12m"
    assert result["meena"] >= .3
    assert result["corrected"] <= -.3
    assert result["farida"] >= .3
