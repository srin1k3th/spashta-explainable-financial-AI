"""Local instrument panel for the Python, Go, and simulated bank services."""

import os
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Literal

import httpx
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from loans.core.schema import load_schema
from loans.data.checks import persona

router = APIRouter()


class ConsoleCase(BaseModel):
    model_config = ConfigDict(extra="forbid")
    persona: Literal["meena", "farida"] = "meena"
    evidence: Literal[
        "original", "missing_payment", "late_payment", "closed_loan", "card_balance"
    ] = "original"
    application: dict = Field(default_factory=dict)
    statement: dict = Field(default_factory=dict)


def prepare(case):
    a = persona(case.persona)
    schema = load_schema()
    for source in ("application", "statement"):
        for name, value in getattr(case, source).items():
            spec = next(
                (
                    f
                    for f in schema.features
                    if f["name"] == name and f["source"] == source
                ),
                None,
            )
            if spec is None:
                raise HTTPException(422, f"Unknown {source} field: {name}")
            if "levels" in spec:
                ok = value in spec["levels"]
            else:
                ok = type(value) in (int, float) and spec["min"] <= value <= spec["max"]
                if ok and isinstance(a[source][name], int):
                    ok = int(value) == value
            if not ok:
                raise HTTPException(422, f"Invalid {source}.{name}")
            a[source][name] = value
    statement = a["statement"]
    if case.evidence in ("missing_payment", "late_payment"):
        late = next(
            (line for line in a["bureau"]["tradelines"] if line["late_month"]), None
        )
        if late is None:
            raise HTTPException(422, "Select Meena to test disputed payment evidence")
        payments = statement["emi_debits"]
        matched = [
            r
            for r in payments
            if r["month"] == late["late_month"]
            and r["tradeline_id"] == late["tradeline_id"]
        ]
        for payment in matched:
            if case.evidence == "missing_payment":
                payments.remove(payment)
            else:
                payment["on_time"] = False
    elif case.evidence == "closed_loan":
        line = next(
            line
            for line in a["bureau"]["tradelines"]
            if line["status"] == "open" and line["emi"] > 0
        )
        statement["loan_closures"].append(
            dict(
                tradeline_id=line["tradeline_id"],
                month=max(statement["months_covered"]),
                amount=line["outstanding"],
            )
        )
    elif case.evidence == "card_balance":
        month = (
            date.fromisoformat(a["as_of"]).replace(day=1) - timedelta(days=1)
        ).strftime("%Y-%m")
        if month not in statement["months_covered"]:
            raise HTTPException(
                422, "Select Farida for a card statement in the most recent month"
            )
        a["bureau"]["tradelines"].append(
            dict(
                tradeline_id="CC-TEST",
                kind="credit_card",
                status="open",
                outstanding=45000,
                credit_limit=50000,
                dpd_bucket_12m=0,
                late_month=None,
                emi=0,
            )
        )
        statement["card_statements"].append(
            dict(tradeline_id="CC-TEST", month=month, closing_balance=5000)
        )
    return a


@router.get("/")
def console():
    return FileResponse(Path(__file__).with_name("console.html"))


@router.get("/api/console/schema")
def schema():
    return load_schema().features


@router.get("/api/console/fixture/{name}")
def fixture(name: Literal["meena", "farida"]):
    return persona(name)


@router.get("/api/console/evaluate")
def evaluation():
    from loans.eval.demo import evaluate

    return evaluate()


# Paths are selected by the server. Browser input never selects a host or URL.
GO = {
    "credit": ("POST", "/api/loans/assess"),
    "credit-demo": ("GET", "/api/demo"),
    "surrogate": ("POST", "/api/lendingclub/assess"),
    "bank-demo": ("GET", "/api/lendingclub/demo"),
    "explain": ("POST", "/api/loans/explain"),
    "ticket": ("POST", "/api/demo/grievance"),
    "ticket-replay": ("GET", "/api/tickets/{ticket}/replay"),
}


@router.post("/api/console/service/{action}")
def service(action: str, payload: dict):
    if action == "bank":
        method, path = "POST", "/v1/decision"
        base = os.getenv("SPASHTA_BANK_URL", "http://127.0.0.1:8766")
    elif action in GO:
        method, path = GO[action]
        base = os.getenv("SPASHTA_GO_URL", "http://127.0.0.1:8765")
        if action == "ticket-replay":
            ticket = payload.get("ticket")
            if not isinstance(ticket, str) or not re.fullmatch(
                r"[A-Za-z0-9_-]{1,128}", ticket
            ):
                raise HTTPException(
                    422, "Supply a ticket ID returned by the grievance endpoint"
                )
            path = path.format(ticket=ticket)
    else:
        raise HTTPException(404, "Unknown operation")
    try:
        result = httpx.request(
            method,
            base.rstrip("/") + path,
            json=payload if method == "POST" else None,
            timeout=25,
            trust_env=False,
        )
    except httpx.RequestError:
        raise HTTPException(
            503, "Service unavailable. Check the Go API or simulated bank process."
        )
    return Response(
        result.content,
        status_code=result.status_code,
        media_type=result.headers.get("content-type", "text/plain").split(";")[0],
    )


@router.get("/console/editor.js")
def editor_script():
    return FileResponse(
        Path(__file__).with_name("editor.js"), media_type="text/javascript"
    )
