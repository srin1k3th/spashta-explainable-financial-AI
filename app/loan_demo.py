"""Single-worker offline loan review, built on the loans/1.0 contract."""

from copy import deepcopy
from datetime import date, timedelta
from functools import lru_cache
import json
import os
from pathlib import Path
from threading import Lock
from typing import Literal
from uuid import uuid4

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field

from loans.core.contract import validate_decision
from loans.core.counted import CountedSocket
from loans.core.explain import Engine
from loans.core.features import emi, encode, to_model_row
from loans.core.schema import load_schema
from loans.data.api import OUT
from loans.data.checks import persona
from record.chain import RecordChain, canonical_json, loans_entry

from app.application_input import SourceApplication
from app.console import ConsoleCase, prepare, router

app = FastAPI(title="Spashta Loan Review")
app.include_router(router)
lock = Lock()
engine = lru_cache(maxsize=1)(Engine.from_m1)


class Application(BaseModel):
    model_config = ConfigDict(extra="forbid")
    persona: Literal["meena", "farida"]
    amount: int | None = Field(default=None, ge=25000, le=1000000)
    months: int | None = Field(default=None, ge=6, le=60)


def discrepancies(a):
    statement = a["statement"]
    covered = set(statement["months_covered"])
    latest = (
        date.fromisoformat(a["as_of"]).replace(day=1) - timedelta(days=1)
    ).strftime("%Y-%m")
    for i, line in enumerate(a["bureau"]["tradelines"]):
        tid = line["tradeline_id"]

        def match(table, month=None):
            return [
                r
                for r in statement[table]
                if r["tradeline_id"] == tid
                and r["month"] in covered
                and (month is None or r["month"] == month)
            ]

        def finding(rule, field, patch, evidence):
            return dict(
                rule=rule,
                index=i,
                field=field,
                patch=patch,
                evidence=evidence,
                line=line,
            )

        month = line["late_month"]
        debits = match("emi_debits", month)
        consistent = all(r["on_time"] for r in match("emi_debits"))
        if (
            month
            and line["dpd_bucket_12m"] == 3
            and len(debits) == 1
            and consistent
            and debits[0]["amount"] > 0
        ):
            yield finding(
                "late_payment",
                "dpd_bucket_12m",
                dict(dpd_bucket_12m=0, late_month=None),
                debits[0],
            )
        closes = match("loan_closures")
        if (
            line["status"] == "open"
            and line["outstanding"] > 0
            and len(closes) == 1
            and closes[0]["amount"] > 0
        ):
            yield finding(
                "loan_closed",
                "status",
                dict(status="closed", outstanding=0, emi=0, closed=closes[0]["month"]),
                closes[0],
            )
        balances = match("card_statements", latest)
        if (
            line["kind"] == "credit_card"
            and len(balances) == 1
            and 0 <= balances[0]["closing_balance"] < line["outstanding"]
        ):
            yield finding(
                "card_balance",
                "outstanding",
                dict(outstanding=balances[0]["closing_balance"]),
                balances[0],
            )


def row(a):
    return encode([to_model_row(a)])[0]


def enrich(a, d, eng):
    def score(other, step):
        z = float(eng.sock.score(row(other), step, d["decision_id"])[0])
        return {
            "outcome": "approved" if z < eng.threshold else "denied",
            "score_logodds": z,
        }

    for f in discrepancies(a):
        corrected = deepcopy(a)
        corrected["bureau"]["tradelines"][f["index"]].update(f["patch"])
        new = score(corrected, "errors")
        delta = d["score_logodds"] - new["score_logodds"]
        weight = 0.9 * min(1, max(0, delta) / max(d["sum_positive"], 1e-12))
        field = f["field"]
        d["error_suspects"].append(
            dict(
                suspect_id=f"S{len(d['error_suspects']) + 1}",
                rule_id=f["rule"],
                rule_version="1",
                field=field,
                tradeline_id=f["line"]["tradeline_id"],
                observed=f["line"][field],
                plausible=f["patch"][field],
                evidence_refs=[f["evidence"]],
                evidence_status="supports",
                suspicion=0.9,
                delta_fix=delta,
                matters_score=weight,
                matters=weight >= 0.15,
                redecision=new,
            )
        )
    d["error_suspects"].sort(key=lambda s: s["matters_score"], reverse=True)
    if d["error_suspects"]:
        s = d["error_suspects"][0]
        d["correction_packet"] = dict(
            draft=True,
            entry={k: s[k] for k in ("tradeline_id", "field", "observed", "plausible")},
            evidence_refs=s["evidence_refs"],
            effect_of_fix=s["redecision"]["outcome"],
            route=["lender", "credit bureau"],
            clock_days=None,
            clock_note=None,
        )
    else:
        d["flags"].append("no_error_found")
    original = a["application"]
    amount, months = original["loan_amount"], original["loan_tenure_months"]
    schema = load_schema()
    amounts = sorted(
        {max(25000, round(amount * k)) for k in schema.feature("loan_amount")["grid"]},
        reverse=True,
    )
    terms = sorted({months, min(60, months + 12), min(60, months + 24)})
    scenarios = []
    if d["outcome"] == "denied":
        for new_amount in amounts:
            for term in terms:
                if (new_amount, term) == (amount, months):
                    continue
                other = deepcopy(a)
                other["application"].update(
                    loan_amount=new_amount, loan_tenure_months=term
                )
                changes = [
                    dict(
                        field=k, **{"from": original[k], "to": other["application"][k]}
                    )
                    for k in ("loan_amount", "loan_tenure_months")
                    if original[k] != other["application"][k]
                ]
                monthly = emi(new_amount, term, schema.constants["new_loan_apr"])
                scenarios.append(
                    dict(
                        amount=new_amount,
                        months=term,
                        changes=changes,
                        installment=round(monthly),
                        interest=round(monthly * term - new_amount),
                        outcome=score(other, "fix")["outcome"],
                    )
                )
        accepted = [s for s in scenarios if s["outcome"] == "approved"]
        if accepted:
            best = min(
                accepted, key=lambda s: (len(s["changes"]), -s["amount"], s["months"])
            )
            d["fix"] = dict(
                changes=best["changes"],
                outcome="approved",
                valid_for_model_version=eng.sock.version_hash,
            )
    d["rows_by_step"] = eng.sock.rows(d["decision_id"])
    return scenarios


def chain():
    return RecordChain(os.getenv("SPASHTA_RECORD", OUT / "demo-audit.jsonl"))


@app.get("/applicant")
def page():
    return FileResponse(Path(__file__).with_name("loans.html"))


@app.post("/api/review")
def review(request: Application):
    a = persona(request.persona)
    if request.amount is not None:
        a["application"]["loan_amount"] = request.amount
    if request.months is not None:
        a["application"]["loan_tenure_months"] = request.months
    return run_review(a)


@app.post("/api/console/editor-template")
def editor_template(request: ConsoleCase):
    a = SourceApplication.model_validate(prepare(request))
    return {
        "record": a.model_dump(mode="json"),
        "schema": SourceApplication.model_json_schema(),
    }


@app.post("/api/console/application")
def score_application(request: SourceApplication):
    a = request.model_dump(mode="json")
    return inspected_review(a)


@app.post("/api/console/review")
def console_review(request: ConsoleCase):
    return inspected_review(prepare(request))


def inspected_review(a):
    result = run_review(a)
    result["model_inputs"] = to_model_row(a)
    result["source_records"] = a
    return result


def run_review(a):
    if (
        to_model_row(a)["foir_after_loan"]
        > load_schema().feature("foir_after_loan")["max"]
    ):
        raise HTTPException(422, "instalment_range")
    with lock:
        eng = engine()
        d = eng.explain_applicant(a, decision_id=str(uuid4()))
        scenarios = enrich(a, d, eng)
        errors = validate_decision(d)
        if errors:
            raise RuntimeError(errors)
        d["record_hash"] = chain().append(loans_entry(d, row(a)))["hash"]
    return json.loads(canonical_json(dict(decision=d, scenarios=scenarios)))


@app.get("/api/replay/{digest}")
def replay(digest: str):
    with lock:
        log = chain()
        if not log.verify()[0]:
            raise HTTPException(409, "Audit chain mismatch")
        record = next((r for r in log.read_all() if r["hash"] == digest), None)
        if record is None:
            raise HTTPException(404, "Unknown decision")
        body = record["body"]
        sock = CountedSocket(engine().sock.adapter)
        if sock.version_hash != body["model_version_hash"]:
            return {"matches": False, "reason": "model version changed"}
        score = float(sock.score(body["inputs"], "replay", digest)[0])
        return {
            "matches": abs(score - body["outputs"]["score_logodds"]) <= 1e-6,
            "score_logodds": score,
            "rows_by_step": sock.rows(digest),
        }


@app.get("/api/examples/{name}")
def saved_example(name: Literal["meena", "farida"]):
    return FileResponse(Path(__file__).with_name("examples") / f"{name}.json")
