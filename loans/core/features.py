"""Turn an Applicant (application + bureau detail + statement) into the 19 model inputs.

Every lane that needs model inputs calls these functions; nobody re-implements them.
"""
from __future__ import annotations

from datetime import date, timedelta

import numpy as np

from .schema import load_schema


def emi(principal: float, tenure_months: float, apr: float) -> float:
    """Standard amortising EMI."""
    r = apr / 12.0
    n = float(tenure_months)
    if r == 0:
        return principal / n
    g = (1 + r) ** n
    return principal * r * g / (g - 1)


def _open_tradelines(applicant: dict) -> list[dict]:
    return [t for t in applicant["bureau"]["tradelines"] if t["status"] == "open"]


def existing_emi_total(applicant: dict) -> float:
    """Sum of EMIs on open non-card tradelines (bureau detail, not a model input)."""
    return float(sum(t.get("emi", 0) or 0 for t in _open_tradelines(applicant) if t["kind"] != "credit_card"))


def foir(existing_emis: float, loan_amount: float, tenure: float, income: float) -> float:
    apr = load_schema().constants["new_loan_apr"]
    return (existing_emis + emi(loan_amount, tenure, apr)) / income


def to_model_row(applicant: dict) -> dict:
    """The 19 model inputs as raw values (strings for categoricals), from the Applicant record."""
    s = load_schema()
    app = applicant["application"]
    bureau = applicant["bureau"]
    st = applicant["statement"]
    tradelines = bureau["tradelines"]
    opens = _open_tradelines(applicant)

    cards = [t for t in opens if t["kind"] == "credit_card"]
    limit = sum(t.get("credit_limit", 0) or 0 for t in cards)
    util = 0.0 if limit <= 0 else min(100.0, 100.0 * sum(t["outstanding"] for t in cards) / limit)

    as_of = date.fromisoformat(applicant.get("as_of", s.as_of))
    window = timedelta(days=s.constants["enquiry_window_days"])
    enq = sum(1 for e in bureau.get("enquiries", []) if as_of - window <= date.fromisoformat(e["date"]) <= as_of)

    row = {
        "credit_vintage_months": float(bureau["credit_vintage_months"]),
        "max_dpd_12m": float(max((t.get("dpd_bucket_12m", 0) for t in tradelines), default=0)),
        "active_loans": float(min(8, sum(1 for t in opens if t["kind"] != "credit_card"))),
        "card_utilisation_pct": float(util),
        "enquiries_6m": float(min(12, enq)),
        "occupation": app["occupation"],
        "monthly_income": float(app["monthly_income"]),
        "income_proof": app["income_proof"],
        "work_tenure_months": float(app["work_tenure_months"]),
        "avg_monthly_balance": float(st["avg_monthly_balance"]),
        "emi_bounces_6m": float(st["emi_bounces_6m"]),
        "income_regularity": float(st["income_regularity"]),
        "months_with_lender": float(st["months_with_lender"]),
        "loan_amount": float(app["loan_amount"]),
        "loan_tenure_months": float(app["loan_tenure_months"]),
        "foir_after_loan": 0.0,
        "age": float(app["age"]),
        "city_tier": float(app["city_tier"]),
        "region_cluster": app["region_cluster"],
    }
    row["foir_after_loan"] = foir(existing_emi_total(applicant), row["loan_amount"],
                                  row["loan_tenure_months"], row["monthly_income"])
    return row


def rederive(original: dict, changed: dict) -> dict:
    """Recompute derived fields after some inputs changed, backing existing EMIs out of the original row.

    existing_emi_total = foir * income - emi(amount, tenure) on the original row, so FOIR can be
    re-derived without the bureau detail (used by deletion tests, the fix grid and jitter).
    """
    apr = load_schema().constants["new_loan_apr"]
    existing = original["foir_after_loan"] * original["monthly_income"] - emi(
        original["loan_amount"], original["loan_tenure_months"], apr)
    out = dict(changed)
    out["foir_after_loan"] = (existing + emi(out["loan_amount"], out["loan_tenure_months"], apr)) / out["monthly_income"]
    return out


def encode(rows) -> np.ndarray:
    """Rows (list of dicts, or a DataFrame) -> float array (n, 19) in schema order; categoricals as codes."""
    s = load_schema()
    if hasattr(rows, "to_dict"):
        rows = rows.to_dict("records")
    X = np.empty((len(rows), len(s.input_names)), dtype=np.float64)
    for j, f in enumerate(s.features):
        name = f["name"]
        if f["type"] == "categorical":
            lv = f["levels"]
            X[:, j] = [v if isinstance(v, (int, float, np.integer, np.floating)) else lv.index(v) for v in (r[name] for r in rows)]
        else:
            X[:, j] = [r[name] for r in rows]
    return X


def decode(X: np.ndarray) -> list[dict]:
    """Inverse of encode: codes back to raw values."""
    s = load_schema()
    out = []
    for x in np.atleast_2d(X):
        r = {}
        for j, f in enumerate(s.features):
            v = x[j]
            r[f["name"]] = f["levels"][int(round(v))] if f["type"] == "categorical" else float(v)
        out.append(r)
    return out
