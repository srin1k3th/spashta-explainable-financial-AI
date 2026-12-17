"""Role-based disclosure (blueprint F27) and display helpers.

The same decision has four views. Fields are stripped server-side so exact values never reach
the customer app:
- applicant: outcome, up to 3 reasons (share rounded to 10%, status, value bucket), many-small-factors
  flag, error suspects that matter (their own record values + evidence), the fix, scenario outcomes.
  No score, threshold, phi, CI, rows, sensitive routing or model internals.
- officer / analyst: everything in the decision except the raw reference medoids.
- auditor: everything, including the officer block, rows by step and sensitive routing tests.
"""
from __future__ import annotations

import hashlib
from copy import deepcopy

from loans.core.codes import bucket
from loans.core.schema import load_schema

ROLES = ("applicant", "officer", "analyst", "auditor")

FIRST_F = ["Meena", "Lakshmi", "Priya", "Kavitha", "Revathi", "Anitha", "Deepa", "Saranya", "Vasuki",
           "Farida", "Selvi", "Jaya", "Malathi", "Nandhini", "Shalini", "Gayathri", "Bhuvana", "Radha"]
FIRST_M = ["Arun", "Karthik", "Suresh", "Ramesh", "Vignesh", "Irfan", "Senthil", "Prakash", "Mohan",
           "Dinesh", "Bala", "Ganesh", "Rajesh", "Murugan", "Saravanan", "Aravind", "Imran", "Kumar"]
INITIALS = "ABCDGJKLMNPRSTV"


def display_name(applicant: dict) -> str:
    """Deterministic synthetic name for an applicant id (labelled synthetic everywhere)."""
    if applicant.get("display_name"):
        return applicant["display_name"]
    aid = applicant["applicant_id"]
    h =int(hashlib.sha256(aid.encode()).hexdigest(), 16)
    pool = FIRST_F if applicant.get("gender") == "F" else FIRST_M
    return f"{pool[h % len(pool)]} {INITIALS[(h // 97) % len(INITIALS)]}."


def _value_label(feature: str, value) -> str:
    try:
        return bucket(feature, value)
    except Exception:
        return ""


def applicant_reasons(d: dict, model_inputs: dict | None) -> list[dict]:
    out = []
    for r in d.get("reasons", []):
        v = (model_inputs or {}).get(r["feature"])
        out.append(dict(rank=r["rank"], feature=r["feature"], group=r["group"], code_id=r["code_id"],
                        share_rounded=r["share_rounded"], status=r["status"], value_label=_value_label(r["feature"], v)
                        if v is not None else r["code_id"].split(".")[-1]))
    return out


def view_loan(result: dict, role: str) -> dict:
    """result = {decision, scenarios, model_inputs?, source_records?}. Returns a role-filtered copy."""
    if role not in ROLES:
        raise ValueError(role)
    d = result["decision"]
    inputs = result.get("model_inputs")
    if role == "applicant":
        suspects = [dict(suspect_id=x["suspect_id"], rule_id=x["rule_id"], field=x["field"],
                         tradeline_id=x["tradeline_id"], observed=x["observed"], plausible=x["plausible"],
                         evidence_refs=x["evidence_refs"], evidence_status=x["evidence_status"],
                         matters=x["matters"], redecision_outcome=x["redecision"]["outcome"])
                    for x in d.get("error_suspects", [])]
        fix = None
        if d.get("fix"):
            fix = dict(changes=d["fix"]["changes"], outcome=d["fix"]["outcome"])
        scenarios = [dict(amount=x["amount"], months=x["months"], installment=x["installment"],
                          interest=x["interest"], outcome=x["outcome"], changes=x["changes"])
                     for x in result.get("scenarios", [])]
        many_small = "many_small_factors" in d.get("flags", [])
        return dict(role=role, decision_id=d["decision_id"], applicant_id=d["applicant_id"],
                    synthetic_applicant=True, outcome=d["outcome"], reasons=applicant_reasons(d, inputs),
                    many_small_factors=many_small, error_suspects=suspects, fix=fix,
                    correction_packet=d.get("correction_packet"), scenarios=scenarios,
                    flags=[f for f in d.get("flags", []) if f in ("no_error_found", "many_small_factors")],
                    model_label=d["model"]["label"], record_hash=d.get("record_hash"))
    out = deepcopy(result)
    dd = out["decision"]
    if role in ("officer", "analyst"):
        dd.get("reference", {}).pop("members", None)
        dd.get("officer", {}).pop("deletions", None) if role == "analyst" else None
    out["role"] = role
    return out


def customer_data(applicant: dict, inputs: dict, decision: dict | None) -> dict:
    """Staff only: what the model saw, grouped by source, with suspicious fields flagged."""
    s = load_schema()
    flagged = {}
    if decision:
        for x in decision.get("error_suspects", []):
            flagged.setdefault(x["tradeline_id"], []).append(x["field"])
    groups = []
    for g, feats in s.groups.items():
        groups.append(dict(group=g, fields=[dict(feature=f, value=inputs.get(f), sensitive=f in s.sensitive,
                                                 actionable=f in s.actionable) for f in feats]))
    return dict(groups=groups, never_used=["gender", "religion", "caste", "name"],
                tradelines=[dict(t, flagged_fields=flagged.get(t["tradeline_id"], []))
                            for t in applicant["bureau"]["tradelines"]],
                enquiries=applicant["bureau"].get("enquiries", []), statement=applicant["statement"],
                application=applicant["application"])
