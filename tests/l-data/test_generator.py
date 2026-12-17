"""P3 acceptance checks on the complete generated database."""
from collections import Counter

import numpy as np
import pandas as pd
import pytest

from loans.core.contract import validate_applicant
from loans.core.features import encode, to_model_row
from loans.core.schema import load_schema
from loans.data import api, generate


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    path = tmp_path_factory.mktemp("p3") / "data.sqlite"
    generate.build(path)
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(api, "DB", path)
        yield


def test_splits(dataset):
    schema = load_schema()
    splits = []
    for name, size in zip(("train", "test", "calib", "refpool"), (40000, 10000, 5000, 5000)):
        df = api.load_split(name)
        assert list(df) == schema.input_names + ["applicant_id", "gender", "default"]
        assert len(df) == size
        assert np.isfinite(encode(df)).all()
        splits.append(df)
    df = pd.concat(splits).set_index("applicant_id")
    assert df.index.is_unique
    for f in schema.features:
        if "min" in f:
            assert df[f["name"]].between(f["min"], f["max"]).all()
    rate = df.default.mean()
    thin = (df.credit_vintage_months < 12).mean()
    print(f"Default {rate:.3%}, thin {thin:.3%}")
    assert .07 <= rate <= .09
    assert thin == .15
    for gender, expected in [("F", .30), ("M", .06)]:
        home = (df[df.gender == gender].occupation == "home_based").mean()
        print(f"Home | {gender} {home:.3%}")
        assert abs(home - expected) < .01
    assert "gender" not in schema.input_names
    for key in df.index[::997]:
        a = api.get_applicant(key)
        assert to_model_row(a) == df.loc[key, schema.input_names].to_dict()
    with pytest.raises(KeyError):
        api.get_applicant("missing")
    with pytest.raises(ValueError):
        api.load_split("unknown")


def test_evidence(dataset):
    labels = api.load_labels()
    assert list(labels) == ["applicant_id", "error_type", "tradeline_id", "field",
                            "true_value", "observed_value"]
    assert labels.applicant_id.is_unique
    by_id = labels.set_index("applicant_id").to_dict("index")
    counts = Counter()
    for a in api.iter_applicants():
        assert validate_applicant(a) == []
        st = a["statement"]
        assert len(st["monthly_credits"]) == len(st["months_covered"]) == 6
        label = by_id.get(a["applicant_id"])
        for t in a["bureau"]["tradelines"]:
            tid = t["tradeline_id"]
            debits = [d for d in st["emi_debits"] if d["tradeline_id"] == tid]
            if label and label["tradeline_id"] == tid:
                assert t[label["field"]] == label["observed_value"]
                kind = label["error_type"]
                counts[kind] += 1
                if kind == "stale_dpd":
                    assert label["true_value"] == 0 and t["dpd_bucket_12m"] == 3
                    assert all(not u["dpd_bucket_12m"] for u in a["bureau"]["tradelines"] if u != t)
                    if debits:
                        assert all(d["on_time"] for d in debits)
                        assert any(d["month"] == t["late_month"] for d in debits)
                        counts["matched"] += 1
                    continue
                if kind == "closed_but_open":
                    assert label["true_value"] == "closed" and t["status"] == "open"
                    assert t["emi"] > 0 and t["outstanding"] > 0
                    assert any(c["tradeline_id"] == tid and c["amount"] > 0 for c in st["loan_closures"])
                if kind == "wrong_outstanding":
                    assert t["outstanding"] > label["true_value"]
                    assert any(c["tradeline_id"] == tid and c["closing_balance"] == label["true_value"]
                               for c in st["card_statements"])
            if t["dpd_bucket_12m"] >= 3:
                counts["genuine"] += 1
                counts["bucket3"] += t["dpd_bucket_12m"] == 3
                if not st["emi_bounces_6m"]:
                    counts["no_bounce"] += 1
                    assert not debits
    print(counts)
    assert len(labels) == 1440
    assert counts["stale_dpd"] == 240
    assert counts["closed_but_open"] == counts["wrong_outstanding"] == 600
    assert counts["matched"] == 168
    assert counts["stale_dpd"] / counts["bucket3"] <= .2
    assert abs(counts["no_bounce"] / counts["genuine"] - .30) < .01


def test_risk_excludes_profile():
    row = dict(max_dpd_12m=3, emi_bounces_6m=2, card_utilisation_pct=80,
               foir_after_loan=.75, enquiries_6m=2, monthly_income=30000,
               income_regularity=.8, income_proof="self_declared")
    expected = 1.2 + 1 + .7 + .54 + .5 + .16 - .4 + .3 + .4 + .01
    for occ in ("salaried", "home_based"):
        assert generate.risk(dict(row, occupation=occ), True, 1, .01) == pytest.approx(expected)
