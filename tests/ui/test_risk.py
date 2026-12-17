"""Default risk, explained: bank console only."""
import numpy as np

from app import risk as R
from tests.ui.test_security import B, C, client, demo, sign_in  # noqa: F401  (fixture)


def test_bands_rise_with_actual_defaults():
    b = R.state()["quality"]["bands"]
    assert b["low"]["actual"] < b["watch"]["actual"] < b["high"]["actual"]
    assert R.state()["quality"]["auc"] > 0.7


def test_attribution_sums_to_gap():
    st = R.state()
    i = int(np.argmax(st["p"]))
    from loans.core.features import encode, to_model_row
    from loans.data import api as d
    e = R.explain_row(encode([to_model_row(d.get_applicant(st["ids"][i]))])[0], "t-sum")
    total = sum(g["value"] for g in e["groups"])
    assert abs(total - (e["score_logodds"] - e["reference_logodds"])) < 1e-6  # exact group Shapley
    assert e["band"] == "high" and e["top_group"] != "profile"


def test_staff_only_and_sensitive_hidden(client):  # noqa: F811
    me = demo(client)["customers"][0]["user_id"]
    sign_in(client, "customer", me)
    assert client.get(f"/api/risk/{me}", headers=C).status_code == 401
    sign_in(client, "bank", "OFF-101")
    r = client.get(f"/api/risk/{me}", headers=B).json()
    prof = next(g for g in r["groups"] if g["group"] == "profile")
    assert prof.get("hidden") and "value" not in prof
    assert not any(k in r["model_inputs"] for k in ("age", "occupation", "city_tier", "region_cluster"))
    assert all(a["feature"] not in R.SENSITIVE_FEATURES for a in r["actions"])
    sign_in(client, "bank", "AUD-301")
    a = client.get(f"/api/risk/{me}", headers=B).json()
    assert "value" in next(g for g in a["groups"] if g["group"] == "profile")
