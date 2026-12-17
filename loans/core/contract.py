"""The Loans contract (docs/contracts/loans.md) as checks on plain JSON dicts.

validate_decision(d) and validate_applicant(a) return a list of problems; [] means valid.
"""
from __future__ import annotations

import re

from .schema import load_schema

CONTRACT_VERSION = "loans/1.0"
BANNED = re.compile(r"\b(fair|clean|verified|proves|guaranteed)\b", re.IGNORECASE)

DECISION_KEYS = {
    "contract_version", "decision_id", "applicant_id", "synthetic_applicant", "model", "threshold_logodds",
    "score_logodds", "prob_default", "outcome", "margin_logodds", "reference", "group_values", "sum_positive",
    "reasons", "sensitive_routed", "sufficiency", "error_suspects", "correction_packet", "fix", "flags",
    "rows_by_step", "record_hash", "mock",
}
REASON_KEYS = {"rank", "feature", "group", "direction", "code_id", "phi", "share_exact", "share_rounded", "status", "test"}
SUSPECT_KEYS = {"suspect_id", "rule_id", "rule_version", "field", "tradeline_id", "observed", "plausible",
                "evidence_refs", "evidence_status", "suspicion", "delta_fix", "matters_score", "matters", "redecision"}
EVIDENCE_STATUS = {"supports", "missing", "conflicting"}
REASON_STATUS = {"confirmed", "greyed"}
OUTCOMES = {"denied", "approved"}


def _strings(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            # User-supplied record identifiers are data, not generated explanation text.
            if k not in {"applicant_id", "tradeline_id"}:
                yield from _strings(v)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            yield from _strings(v)


def banned_words(obj) -> list[str]:
    return sorted({m.group(0).lower() for s in _strings(obj) for m in BANNED.finditer(s)})


def validate_decision(d: dict) -> list[str]:
    s = load_schema()
    errs: list[str] = []
    missing = DECISION_KEYS - set(d)
    if missing:
        errs.append(f"missing keys: {sorted(missing)}")
        return errs
    if d["contract_version"] != CONTRACT_VERSION:
        errs.append(f"contract_version must be {CONTRACT_VERSION}")
    if d["synthetic_applicant"] is not True:
        errs.append("synthetic_applicant must be true")
    if d["outcome"] not in OUTCOMES:
        errs.append(f"outcome must be one of {sorted(OUTCOMES)}")
    elif (d["score_logodds"] >= d["threshold_logodds"]) != (d["outcome"] == "denied"):
        errs.append("outcome disagrees with score vs threshold (denied iff score_logodds >= threshold_logodds)")
    if set(d["group_values"]) != set(s.groups):
        errs.append("group_values must have exactly the 5 schema groups")

    reasons = d["reasons"]
    if len(reasons) > 3:
        errs.append("reasons: at most 3")
    for r in reasons:
        miss = REASON_KEYS - set(r)
        if miss:
            errs.append(f"reason missing keys {sorted(miss)}")
            continue
        if r["feature"] in s.sensitive:
            errs.append(f"reason uses sensitive field {r['feature']}")
        if r["feature"] not in s.input_names:
            errs.append(f"reason feature {r['feature']} not in schema")
        if r["status"] not in REASON_STATUS:
            errs.append(f"reason status must be one of {sorted(REASON_STATUS)}")
        sr = r["share_rounded"]
        if abs(round(sr * 10) - sr * 10) > 1e-9 or not 0 <= sr <= 1:
            errs.append("share_rounded must be a multiple of 0.1 in [0, 1]")

    for x in d["sensitive_routed"]:
        if x.get("feature") not in s.sensitive:
            errs.append(f"sensitive_routed holds a non-sensitive field {x.get('feature')}")

    for e in d["error_suspects"]:
        miss = SUSPECT_KEYS - set(e)
        if miss:
            errs.append(f"error suspect missing keys {sorted(miss)}")
            continue
        if e["evidence_status"] not in EVIDENCE_STATUS:
            errs.append(f"evidence_status must be one of {sorted(EVIDENCE_STATUS)}")
        if e["redecision"] is not None and e["evidence_status"] != "supports":
            errs.append("a re-decision is shown only when the evidence supports the correction")

    cp = d["correction_packet"]
    if cp is not None and cp.get("draft") is not True:
        errs.append("correction_packet must be a draft (draft: true); it is never submitted")

    fx = d["fix"]
    if fx is not None:
        ch = fx.get("changes", [])
        if len(ch) > 2:
            errs.append("fix: at most 2 changed fields")
        for c in ch:
            if c["field"] in s.sensitive:
                errs.append(f"fix changes sensitive field {c['field']}")
            elif c["field"] not in s.actionable:
                errs.append(f"fix changes non-actionable field {c['field']}")
        if not fx.get("valid_for_model_version"):
            errs.append("fix must name valid_for_model_version")

    bad = banned_words(d)
    if bad:
        errs.append(f"banned words in decision text: {bad}")
    return errs


def validate_applicant(a: dict) -> list[str]:
    errs = []
    for k in ("applicant_id", "synthetic_applicant", "gender", "application", "bureau", "statement"):
        if k not in a:
            errs.append(f"applicant missing {k}")
    if errs:
        return errs
    if a["synthetic_applicant"] is not True:
        errs.append("synthetic_applicant must be true")
    for t in a["bureau"].get("tradelines", []):
        for k in ("tradeline_id", "kind", "status", "outstanding", "emi", "dpd_bucket_12m"):
            if k not in t:
                errs.append(f"tradeline {t.get('tradeline_id')} missing {k}")
    for k in ("avg_monthly_balance", "emi_bounces_6m", "income_regularity", "months_with_lender",
              "monthly_credits", "emi_debits"):
        if k not in a["statement"]:
            errs.append(f"statement missing {k}")
    return errs
