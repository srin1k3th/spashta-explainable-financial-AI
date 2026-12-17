"""Online loan application for the customer app, modelled on Indian netbanking flows (docs/APP-SECURITY.md).

Steps: prefilled details -> amount and tenure with a live quote -> separate consents -> review and sign
with a one-time code -> reference number and instant decision -> if approved, a Key Fact Statement the
customer accepts with another one-time code. Everything is synthetic: no bureau is called, no money moves.

Sensitive fields (age, occupation, city tier, region) are shown but never editable here.
"""
from __future__ import annotations

import hashlib
import json
import time
from copy import deepcopy
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app import security as S
from app import store

router = APIRouter()

PRODUCT = dict(id="personal", name="Personal loan", rate_pct=16.0, fee_inr=2000)  # synthetic bank's product
COOLING_OFF_DAYS = 3  # this synthetic bank's own setting, not a regulatory figure
CONSENT_VERSION = "v1"
CONSENTS = {
    "bureau": dict(required=True),      # fetch my credit record
    "statement": dict(required=True),   # read my bank statement summary (score + error check)
    "processing": dict(required=True),  # process my data for this application
    "updates": dict(required=False),    # send me updates in my language
}
EDITABLE = {"monthly_income": (8000, 300000), "work_tenure_months": (0, 480)}
PROOFS = ("salary_slip", "itr", "bank_statement", "self_declared")
PURPOSES = ("home_repair", "education", "medical", "business", "wedding", "other")
SENSITIVE_SHOWN = ("age", "occupation", "city_tier")

SCHEMA = """
CREATE TABLE IF NOT EXISTS applications (ref TEXT PRIMARY KEY, applicant_id TEXT, created REAL, status TEXT,
  body TEXT);
"""


def _db():
    c = store.db()
    if getattr(store, "_apply_ready", None) is not c:
        c.executescript(SCHEMA)
        store._apply_ready = c
    return c


def _save(a: dict):
    with store._lock:
        _db().execute("INSERT OR REPLACE INTO applications VALUES (?,?,?,?,?)",
                      (a["ref"], a["applicant_id"], a["created"], a["status"], json.dumps(a)))
        _db().commit()


def _get(ref: str) -> dict | None:
    with store._lock:
        r = _db().execute("SELECT body FROM applications WHERE ref=?", (ref,)).fetchone()
    return json.loads(r[0]) if r else None


def applications_for(aid: str | None = None, limit: int = 100) -> list[dict]:
    q, args = "SELECT body FROM applications", []
    if aid:
        q += " WHERE applicant_id=?"
        args.append(aid)
    q += " ORDER BY created DESC LIMIT ?"
    args.append(limit)
    with store._lock:
        rows = _db().execute(q, args).fetchall()
    return [json.loads(r[0]) for r in rows]


def _next_ref() -> str:
    with store._lock:
        n = _db().execute("SELECT COUNT(*) FROM applications").fetchone()[0]
    return f"SPA-{datetime.now(timezone.utc):%y%m%d}-{n + 1:04d}"


# ------------------------------------------------------------------ Key Fact Statement maths
def quote(amount: int, months: int, rate_pct: float = PRODUCT["rate_pct"], fee: int = PRODUCT["fee_inr"]) -> dict:
    """Reducing-balance EMI at the product rate; all-in APR solves amount - fee = PV(EMIs)."""
    r = rate_pct / 1200
    emi = amount * r / (1 - (1 + r) ** -months)
    net = amount - fee

    def pv(m):
        return emi * (1 - (1 + m) ** -months) / m

    lo, hi = 1e-9, 1.0
    for _ in range(200):  # pv is decreasing in the rate
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if pv(mid) > net else (lo, mid)
    total = emi * months
    return dict(amount_inr=amount, months=months, rate_pct=rate_pct, fee_inr=fee, emi_inr=round(emi),
                interest_inr=round(total - amount), total_repayable_inr=round(total + fee),
                net_disbursed_inr=net, apr_pct=round(12 * (lo + hi) / 2 * 100, 2))


def kfs(application: dict) -> dict:
    q = quote(application["fields"]["loan_amount"], application["fields"]["loan_tenure_months"])
    return dict(q, product=PRODUCT["name"], lender="Bank X (synthetic)", cooling_off_days=COOLING_OFF_DAYS,
                recovery="Bank staff only; no third-party recovery agents (synthetic bank policy)",
                grievance="In-app grievance desk, then the lender's grievance officer",
                synthetic=True)


# ------------------------------------------------------------------ requests
class Fields(BaseModel):
    loan_amount: int = Field(ge=25000, le=1000000)
    loan_tenure_months: int = Field(ge=6, le=60)
    monthly_income: int = Field(ge=8000, le=300000)
    work_tenure_months: int = Field(ge=0, le=480)
    income_proof: str
    purpose: str


class SignReq(BaseModel):
    fields: Fields
    consents: dict[str, bool]


class CodeReq(BaseModel):
    challenge_id: str = Field(max_length=64)
    code: str = Field(max_length=12)


class QuoteReq(BaseModel):
    amount: int = Field(ge=25000, le=1000000)
    months: int = Field(ge=6, le=60)


# ------------------------------------------------------------------ endpoints
@router.get("/api/apply/prefill")
def prefill(request: Request):
    from app.server import get_applicant
    from app.views import display_name
    p = S.customer(request)
    a = get_applicant(p["user_id"])
    ap = a["application"]
    return dict(name=display_name(a), mobile=S.masked_mobile(p["user_id"]), synthetic_applicant=True,
                locked={k: ap[k] for k in SENSITIVE_SHOWN if k in ap},
                fields=dict(loan_amount=int(ap["loan_amount"]), loan_tenure_months=int(ap["loan_tenure_months"]),
                            monthly_income=int(ap["monthly_income"]), work_tenure_months=int(ap["work_tenure_months"]),
                            income_proof=ap["income_proof"], purpose="other"),
                limits=dict(loan_amount=(25000, 1000000), loan_tenure_months=(6, 60), **EDITABLE),
                proofs=PROOFS, purposes=PURPOSES, consents=CONSENTS, consent_version=CONSENT_VERSION,
                product=PRODUCT, quote=quote(int(ap["loan_amount"]), int(ap["loan_tenure_months"])))


@router.post("/api/apply/quote")
def live_quote(req: QuoteReq, request: Request):
    S.customer(request)
    return quote(req.amount, req.months)


def _validate(req: SignReq):
    f = req.fields
    if f.income_proof not in PROOFS or f.purpose not in PURPOSES:
        raise HTTPException(422, "Unknown income proof or purpose")
    missing = [k for k, v in CONSENTS.items() if v["required"] and not req.consents.get(k)]
    if missing:
        raise HTTPException(422, f"Consent needed: {', '.join(missing)}")
    unknown = set(req.consents) - set(CONSENTS)
    if unknown:
        raise HTTPException(422, "Unknown consent")


@router.post("/api/apply/sign")
def sign(req: SignReq, request: Request):
    """Step 4: the customer reviews and asks for a one-time code to sign the application."""
    p = S.customer(request)
    _validate(req)
    return S.new_otp("customer", p["user_id"], "apply", dict(fields=req.fields.model_dump(), consents=req.consents))


@router.post("/api/apply/submit")
def submit(req: CodeReq, request: Request):
    from app.server import get_applicant, run_loan
    p = S.customer(request)
    body = S.check_otp(req.challenge_id, req.code, "customer", p["user_id"], "apply")
    fields, consents = body["fields"], body["consents"]
    now = time.time()
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    record = deepcopy(get_applicant(p["user_id"]))
    for k in ("loan_amount", "loan_tenure_months", "monthly_income", "work_tenure_months", "income_proof"):
        record["application"][k] = fields[k]
    from app.application_input import SourceApplication
    from app.views import display_name
    record["synthetic_applicant"] = True
    record["display_name"] = display_name(record)
    try:
        record = SourceApplication.model_validate(record).model_dump(mode="json")
    except Exception as e:
        raise HTTPException(422, f"Invalid application: {e}")
    ref = _next_ref()
    given = {k: dict(given=bool(v), at=stamp, version=CONSENT_VERSION, withdrawn=None) for k, v in consents.items()}
    store.save_applicant(record)
    result = run_loan(record, kind="loan")
    d = result["decision"]
    a = dict(ref=ref, applicant_id=p["user_id"], created=now, channel="online", status="decided",
             outcome=d["outcome"], decision_id=d["decision_id"], record_hash=d["record_hash"],
             fields=fields, consents=given,
             consent_hash=hashlib.sha256(json.dumps(given, sort_keys=True).encode()).hexdigest(),
             signed=dict(method="one-time code", to=S.masked_mobile(p["user_id"]), at=stamp),
             timeline=[dict(step="submitted", at=stamp), dict(step="credit_record_checked", at=stamp),
                       dict(step="decided", at=stamp, outcome=d["outcome"])],
             synthetic_applicant=True)
    if d["outcome"] == "approved":
        a["kfs"] = kfs(a)
    _save(a)
    store.emit("application", dict(ref=ref, applicant_id=p["user_id"], outcome=d["outcome"]))
    return a


@router.get("/api/apply/mine")
def mine(request: Request):
    p = S.customer(request)
    return applications_for(p["user_id"])


def _own(ref: str, p: dict) -> dict:
    a = _get(ref)
    if not a or a["applicant_id"] != p["user_id"]:
        raise HTTPException(404, "Unknown application")
    return a


@router.get("/api/apply/{ref}")
def one(ref: str, request: Request):
    p = S.anyone(request)
    if p["role"] == "applicant":
        return _own(ref, p)
    a = _get(ref)
    if not a:
        raise HTTPException(404, "Unknown application")
    S.log_access(p, "view_application", ref)
    return a


@router.post("/api/apply/{ref}/accept-code")
def accept_code(ref: str, request: Request):
    p = S.customer(request)
    a = _own(ref, p)
    if a["outcome"] != "approved" or a["status"] != "decided":
        raise HTTPException(409, "This application cannot be accepted")
    if any(a["consents"][k]["withdrawn"] for k, v in CONSENTS.items() if v["required"] and k in a["consents"]):
        raise HTTPException(409, "A required consent was withdrawn")
    return S.new_otp("customer", p["user_id"], "accept", dict(ref=ref))


@router.post("/api/apply/{ref}/accept")
def accept(ref: str, req: CodeReq, request: Request):
    p = S.customer(request)
    a = _own(ref, p)
    body = S.check_otp(req.challenge_id, req.code, "customer", p["user_id"], "accept")
    if body.get("ref") != ref:
        raise HTTPException(400, "Code was for another application")
    if a["status"] != "decided" or a["outcome"] != "approved":
        raise HTTPException(409, "This application cannot be accepted")
    now = datetime.now(timezone.utc)
    a.update(status="accepted", accepted=dict(at=now.isoformat(timespec="seconds"), method="one-time code",
                                              cooling_off_ends=(now + timedelta(days=COOLING_OFF_DAYS)).date().isoformat(),
                                              note="Simulated: no money moves"))
    a["timeline"].append(dict(step="accepted", at=a["accepted"]["at"]))
    _save(a)
    store.emit("application", dict(ref=ref, applicant_id=p["user_id"], status="accepted"))
    return a


@router.post("/api/apply/{ref}/consents/{key}/withdraw")
def withdraw(ref: str, key: str, request: Request):
    p = S.customer(request)
    a = _own(ref, p)
    c = a["consents"].get(key)
    if not c or not c["given"]:
        raise HTTPException(404, "No such consent")
    if c["withdrawn"]:
        return a
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
    c["withdrawn"] = stamp
    if CONSENTS[key]["required"] and a["status"] == "decided":
        a["status"] = "withdrawn"
    a["timeline"].append(dict(step=f"consent_withdrawn_{key}", at=stamp))
    _save(a)
    store.emit("application", dict(ref=ref, applicant_id=p["user_id"], status=a["status"]))
    return a


@router.get("/api/applications")
def all_applications(request: Request, limit: int = 100):
    S.staff(request)
    return [dict(ref=a["ref"], applicant_id=a["applicant_id"], created=a["created"], status=a["status"],
                 outcome=a.get("outcome"), decision_id=a.get("decision_id"), amount=a["fields"]["loan_amount"],
                 months=a["fields"]["loan_tenure_months"], purpose=a["fields"]["purpose"],
                 consents={k: (v["given"] and not v["withdrawn"]) for k, v in a["consents"].items()},
                 channel=a.get("channel", "online")) for a in applications_for(None, limit)]
