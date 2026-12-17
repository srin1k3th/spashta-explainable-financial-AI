"""Reason codes: (feature, direction, bucket) -> code_id. Screens map code_ids to EN/TA text."""
from __future__ import annotations

from .schema import load_schema

# Upper bounds of each bucket (value < bound), last bucket open-ended. Labels are part of the code id.
BUCKETS = {
    "credit_vintage_months": [(12, "lt12"), (36, "12-36"), (None, "36+")],
    "active_loans": [(2, "0-1"), (3, "2"), (None, "3+")],
    "card_utilisation_pct": [(30, "lt30"), (60, "30-60"), (None, "60+")],
    "enquiries_6m": [(1, "0"), (4, "1-3"), (None, "4+")],
    "monthly_income": [(20000, "lt20k"), (50000, "20-50k"), (None, "50k+")],
    "work_tenure_months": [(12, "lt12"), (36, "12-36"), (None, "36+")],
    "avg_monthly_balance": [(10000, "lt10k"), (50000, "10-50k"), (None, "50k+")],
    "emi_bounces_6m": [(1, "0"), (3, "1-2"), (None, "3+")],
    "income_regularity": [(0.5, "lt0.5"), (0.8, "0.5-0.8"), (None, "0.8+")],
    "months_with_lender": [(12, "lt12"), (36, "12-36"), (None, "36+")],
    "loan_amount": [(100000, "lt1L"), (300000, "1-3L"), (None, "3L+")],
    "loan_tenure_months": [(13, "le12"), (37, "13-36"), (None, "37+")],
    "foir_after_loan": [(0.4, "lt40"), (0.6, "40-60"), (None, "60+")],
}


def bucket(feature: str, value) -> str:
    s = load_schema()
    f = s.feature(feature)
    if f.get("levels"):
        return f["levels"][int(round(value))] if not isinstance(value, str) else value
    for bound, label in BUCKETS.get(feature, [(None, "any")]):
        if bound is None or value < bound:
            return label
    return "any"


def code_id(feature: str, value, direction: str) -> str:
    """direction: 'up' (higher than the reference), 'down' (lower) or 'is' (categorical level)."""
    return f"{feature}.{direction}.{bucket(feature, value)}"
