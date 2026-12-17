"""Spashta product server: customer app + bank console + stage view on one live engine.

Run:  python -m uvicorn app.server:app --port 8780      (see app/README.md)
Docs: docs/APP-SPEC.md (screens), app/README.md (how it works, handover).

Everything is offline and synthetic. Loans decisions come from the L-core engine (group Shapley +
Confirmed-driver gate) via app.loan_demo.run_review, which also runs the bureau-vs-statement detector,
the tested fix scenarios and writes the hash-linked record.
"""
from __future__ import annotations

import hashlib
import io
import json
import threading
import time
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import security as S
from app import store
from app.apply import applications_for
from app.apply import router as apply_router
from app.programs import router as programs_router
from app.risk import router as risk_router
from app.hub import router as hub_router
from app.live import record_decision
from app.live import router as live_router
from app import compare as C
from app import loan_demo as L
from app.views import ROLES, customer_data, display_name, view_loan
from loans.core.features import encode, to_model_row
from loans.core.schema import load_schema
from loans.data import api as data_api
from record.chain import RecordChain, canonical_json

HERE = Path(__file__).resolve().parent
UI = HERE / "ui"
COPY = HERE / "copy"
APPLICANT_RECHECKS = 5

app = FastAPI(title="Spashta", version="1.0")
app.mount("/ui", StaticFiles(directory=UI), name="ui")
app.mount("/copy", StaticFiles(directory=COPY), name="copy")
app.middleware("http")(S.middleware)
app.include_router(apply_router)
app.include_router(programs_router)
app.include_router(risk_router)
app.include_router(hub_router)
app.include_router(live_router)


@app.api_route("/", methods=["GET", "HEAD"])
def index():
    return FileResponse(UI / "index.html")


# Three-screen demo: one short address per PC (same UI; the hash route picks the screen)
@app.get("/applicant")
def applicant_pc():
    return RedirectResponse("/#/c")


@app.get("/banker")
def banker_pc():
    return RedirectResponse("/#/b")


@app.get("/monitor")
def monitor_pc():
    return RedirectResponse("/#/monitor")


# ======================================================================== sign-in (app/security.py)
class LoginReq(BaseModel):
    app: str
    user_id: str = Field(max_length=40)
    password: str = Field(max_length=200)


class CodeReq(BaseModel):
    app: str
    challenge_id: str = Field(max_length=64)
    code: str = Field(max_length=12)


def _app(a: str) -> str:
    if a not in S.COOKIE:
        raise HTTPException(400, "app must be customer, bank or monitor")
    return a


@app.post("/api/auth/login")
def auth_login(req: LoginReq):
    return S.start_login(_app(req.app), req.user_id, req.password)


@app.post("/api/auth/code")
def auth_code(req: CodeReq, response: Response):
    return S.finish_login(_app(req.app), req.challenge_id, req.code, response)


@app.get("/api/auth/me")
def auth_me(request: Request):
    p = S.session(request)
    hist = S.login_history(p["app"], p["user_id"], 6)
    ok = [h for h in hist if h["ok"]]
    return dict(p, last_sign_in=ok[1]["ts"] if len(ok) > 1 else None, history=hist,
                mobile=S.masked_mobile(p["user_id"]))


@app.post("/api/auth/logout")
def auth_logout(request: Request, response: Response):
    S.logout(request, response, S.app_of(request))
    return dict(ok=True)


@app.get("/api/auth/demo")
def auth_demo():
    """Demo helper: synthetic accounts to sign in with. Off when SPASHTA_DEMO=0."""
    if not S.DEMO:
        raise HTTPException(404, "Not available")
    idx = applicant_index()["items"]
    picks = [r["applicant_id"] for r in idx if r["denied"] and r["record_flags"]][:3] + \
            [r["applicant_id"] for r in idx if not r["denied"]][:2]
    return dict(password=S.DEMO_PASSWORD, customers=[dict(user_id=a, name=display_name(get_applicant(a))) for a in picks],
                staff=[dict(user_id=k, **v) for k, v in S.STAFF.items()],
                monitors=[dict(user_id=k, **v) for k, v in S.MONITORS.items()])


# ======================================================================== helpers
def _role(role: str) -> str:
    if role not in ROLES:
        raise HTTPException(400, f"role must be one of {ROLES}")
    return role


def get_applicant(aid: str) -> dict:
    """Custom or corrected record first (app store), then the generated population."""
    rec = store.get_custom_applicant(aid)
    if rec is not None:
        return rec
    try:
        return data_api.get_applicant(aid)
    except KeyError:
        raise HTTPException(404, f"Unknown applicant {aid}")
    except Exception as e:  # data not generated yet
        raise HTTPException(503, f"Synthetic data not ready: {e}")


def run_loan(applicant: dict, kind: str = "loan") -> dict:
    """Live engine run; stores the full result and returns it. Refuses if the model file was changed."""
    if not S.model_integrity()["ok"]:
        raise HTTPException(503, "Bank model does not match its manifest; decisions paused")
    result = L.inspected_review(deepcopy(applicant))  # runs in a worker thread (sync endpoint), not the event loop
    d = result["decision"]
    record_decision(d)
    store.save_decision(d["decision_id"], d["applicant_id"], kind, result, applicant)
    store.emit("decision", dict(decision_id=d["decision_id"], applicant_id=d["applicant_id"], kind=kind,
                                outcome=d["outcome"]))
    return result


def stored(decision_id: str) -> tuple[dict, dict]:
    got = store.get_decision(decision_id)
    if not got:
        raise HTTPException(404, "Unknown decision")
    return got


def current_loan(aid: str, fresh: bool = False) -> dict:
    if not fresh:
        got = store.latest_decision(aid, "loan")
        if got:
            return got[0]
    return run_loan(get_applicant(aid))


def summary_card(result: dict) -> dict:
    d = result["decision"]
    return dict(decision_id=d["decision_id"], outcome=d["outcome"],
                amount=result["source_records"]["application"]["loan_amount"],
                months=result["source_records"]["application"]["loan_tenure_months"],
                has_error=any(x["matters"] for x in d["error_suspects"]), has_fix=bool(d["fix"]),
                created=d.get("officer", {}).get("seconds"))


# ======================================================================== applicant index
_index: dict | None = None
_index_lock = threading.Lock()


def applicant_index() -> dict:
    """Scores the held-out test split once and runs the record checker, for the picker filters."""
    global _index
    with _index_lock:
        if _index is not None:
            return _index
        cache = data_api.OUT / "app_index.json"
        meta = json.loads((data_api.OUT / "m1_meta.json").read_text())
        if cache.exists():
            c = json.loads(cache.read_text())
            if c.get("model_sha256") == meta["sha256"]:
                _index = c
                return _index
        frame = data_api.load_split("test")
        rows = frame[load_schema().input_names].to_dict("records")
        eng = L.engine()
        with L.lock:
            z = eng.sock.score(encode(rows), step="other", decision_id="index")
        ids = list(frame.applicant_id)
        denied = {i for i, v in zip(ids, z) if v >= eng.threshold}
        idset = set(ids)
        flagged = {}
        for a in data_api.iter_applicants():
            if a["applicant_id"] in idset:
                n = len(list(L.discrepancies(a)))
                if n:
                    flagged[a["applicant_id"]] = n
        items = [dict(applicant_id=i, denied=i in denied, record_flags=flagged.get(i, 0)) for i in ids]
        _index = dict(model_sha256=meta["sha256"], items=items, n=len(items), denied=len(denied),
                      flagged=len(flagged), flagged_denied=len(denied & set(flagged)))
        cache.write_text(json.dumps(_index))
        return _index


@app.get("/api/status")
def status():
    out = dict(data=data_api.DB.exists(), model=(data_api.OUT / "m1_meta.json").exists(), fraud=fraud_ready())
    if out["model"]:
        meta = json.loads((data_api.OUT / "m1_meta.json").read_text())
        out["m1"] = dict(name=meta["name"], label=meta["label"], sha256=meta["sha256"][:12],
                         approval_rate=meta.get("approval_rate_calib"))
    ok, bad = L.chain().verify()
    out["record"] = dict(intact=ok, first_bad=bad, n=len(L.chain().read_all()))
    out["model_integrity"] = S.model_integrity()
    return out


@app.get("/api/applicants")
def applicants(request: Request, filter: str = "denied_flagged", q: str = "", limit: int = 30, offset: int = 0):
    S.staff(request)
    idx = applicant_index()["items"]
    if filter == "custom":
        recs = store.list_custom_applicants()
        items = [dict(applicant_id=r["applicant_id"], denied=None, record_flags=None) for r in recs
                 if r["applicant_id"].startswith("N")]
    else:
        f = {"denied_flagged": lambda r: r["denied"] and r["record_flags"],
             "denied": lambda r: r["denied"], "approved": lambda r: not r["denied"],
             "flagged": lambda r: r["record_flags"], "all": lambda r: True}.get(filter)
        if f is None:
            raise HTTPException(400, "unknown filter")
        items = [r for r in idx if f(r)]
    if q:
        items = [r for r in items if q.upper() in r["applicant_id"]]
    page = items[offset:offset + limit]
    out = []
    for r in page:
        a = get_applicant(r["applicant_id"])
        out.append(dict(r, name=display_name(a), occupation=a["application"]["occupation"],
                        amount=a["application"]["loan_amount"], months=a["application"]["loan_tenure_months"],
                        income=a["application"]["monthly_income"]))
    return dict(total=len(items), items=out)


@app.get("/api/applicants/{aid}")
def applicant(aid: str, request: Request):
    S.log_access(S.staff(request), "view_applicant", aid)
    a = get_applicant(aid)
    return dict(record=a, name=display_name(a), model_inputs=to_model_row(a))


class NewApplicant(BaseModel):
    base_id: str | None = None
    record: dict


@app.post("/api/applicants")
def create_applicant(req: NewApplicant, request: Request):
    S.staff(request, ("officer", "auditor"))
    from app.application_input import SourceApplication
    rec = deepcopy(req.record)
    rec["applicant_id"] = store.next_custom_id()
    rec["synthetic_applicant"] = True
    rec["gender"] = rec.get("gender") if rec.get("gender") in ("F", "M") else "F"
    rec["display_name"] = str(rec.get("display_name") or display_name(rec))[:160]
    rec.pop("name", None)
    try:
        clean = SourceApplication.model_validate(rec).model_dump(mode="json")
    except Exception as e:
        raise HTTPException(422, f"Invalid application: {e}")
    store.save_applicant(clean)
    return dict(applicant_id=clean["applicant_id"], name=display_name(clean))


# ======================================================================== customer home
@app.get("/api/customers/{aid}/home")
def customer_home(aid: str, request: Request):
    S.customer(request, aid)
    a = get_applicant(aid)
    loan = current_loan(aid)
    cards = [dict(kind="loan", **summary_card(loan))]
    try:
        o = rank_offers(OffersReq(applicant_id=aid))
        cards.append(dict(kind="offers", n_eligible=sum(x["eligible"] for x in o["offers"]),
                          steering_flag=o["steering_flag"]))
    except HTTPException:
        pass
    if fraud_ready():
        try:
            p = fraud_api().customer_payment(aid)
            if p:
                cards.append(dict(kind="payment", **p))
        except Exception:
            pass
    tickets = store.list_tickets(applicant_id=aid)
    cards.append(dict(kind="applications", items=[dict(ref=x["ref"], status=x["status"], outcome=x.get("outcome"),
                                                       created=x["created"]) for x in applications_for(aid)[:3]]))
    return dict(applicant_id=aid, name=display_name(a), synthetic_applicant=True, cards=cards,
                tickets=[dict(ticket_id=t["ticket_id"], status=t["status"], outcome=t.get("new_outcome"))
                         for t in tickets])


# ======================================================================== loans
class ExplainReq(BaseModel):
    applicant_id: str
    role: str = "applicant"
    fresh: bool = False


@app.post("/api/loans/explain")
def loans_explain(req: ExplainReq, request: Request):
    _role(req.role)
    p = S.anyone(request)
    if p["role"] == "applicant" and req.applicant_id != p["user_id"]:
        raise HTTPException(403, "You can only see your own record")
    req.role = S.view_role(p, req.role)
    if p["role"] != "applicant":
        S.log_access(p, "explain", req.applicant_id)
    t = time.perf_counter()
    result = current_loan(req.applicant_id, fresh=req.fresh)
    out = view_loan(result, req.role)
    out["served_ms"] = round((time.perf_counter() - t) * 1000)
    out["name"] = display_name(result["source_records"])
    out["rechecks_left"] = store.rechecks_left(result["decision"]["decision_id"], APPLICANT_RECHECKS)
    out["application"] = result["source_records"]["application"]
    return out


@app.get("/api/loans/decisions/{decision_id}")
def loans_decision(decision_id: str, request: Request, role: str = "applicant"):
    _role(role)
    p = S.anyone(request)
    role = S.view_role(p, role)
    result, _ = stored(decision_id)
    S.owns_decision(p, result)
    if p["role"] != "applicant":
        S.log_access(p, "view_decision", decision_id)
    out = view_loan(result, role)
    out["name"] = display_name(result["source_records"])
    out["application"] = result["source_records"]["application"]
    out["rechecks_left"] = store.rechecks_left(decision_id, APPLICANT_RECHECKS)
    return out


@app.get("/api/loans/decisions/{decision_id}/data")
def loans_data(decision_id: str, request: Request, role: str = "officer"):
    # Staff only: the applicant never sees the model's inputs.
    S.log_access(S.staff(request), "view_model_inputs", decision_id)
    result, applicant = stored(decision_id)
    return customer_data(result["source_records"], result["model_inputs"], result["decision"])


class RecheckReq(BaseModel):
    decision_id: str
    role: str = "applicant"
    suspect_id: str | None = None          # correct this entry with the plausible value
    amount: int | None = Field(default=None, ge=25000, le=1000000)
    months: int | None = Field(default=None, ge=6, le=60)
    income_proof: str | None = None


def apply_suspect(a: dict, d: dict, suspect_id: str) -> dict:
    s = next((x for x in d["error_suspects"] if x["suspect_id"] == suspect_id), None)
    if s is None:
        raise HTTPException(404, "Unknown suspect")
    for f in L.discrepancies(a):
        if f["line"]["tradeline_id"] == s["tradeline_id"] and f["field"] == s["field"]:
            a["bureau"]["tradelines"][f["index"]].update(f["patch"])
            return a
    raise HTTPException(409, "Entry no longer matches the evidence")


@app.post("/api/loans/recheck")
def loans_recheck(req: RecheckReq, request: Request):
    _role(req.role)
    p = S.anyone(request)
    req.role = "applicant" if p["role"] == "applicant" else "officer"
    result, applicant = stored(req.decision_id)
    S.owns_decision(p, result)
    if p["role"] != "applicant":
        S.log_access(p, "recheck", req.decision_id)
    if req.role == "applicant":
        ok, left = store.use_recheck(req.decision_id, APPLICANT_RECHECKS)
        if not ok:
            raise HTTPException(429, "No checks left for this decision")
    else:
        left = None
    a = deepcopy(result["source_records"])
    changes = []
    if req.suspect_id:
        apply_suspect(a, result["decision"], req.suspect_id)
        changes.append(dict(kind="correction", suspect_id=req.suspect_id))
    app_ = a["application"]
    for key, field in (("amount", "loan_amount"), ("months", "loan_tenure_months"), ("income_proof", "income_proof")):
        v = getattr(req, key)
        if v is not None and v != app_[field]:
            changes.append(dict(kind="terms", field=field, **{"from": app_[field], "to": v}))
            app_[field] = v
    if not changes:
        raise HTTPException(400, "Nothing to check")
    try:
        new = run_loan(a, kind="recheck")
    except HTTPException as e:
        if e.status_code == 422:
            return dict(ok=False, reason="instalment_range", rechecks_left=left)
        raise
    before, after = result["decision"], new["decision"]
    out = dict(ok=True, changes=changes, before=before["outcome"], after=after["outcome"],
               new_decision_id=after["decision_id"], record_hash=after["record_hash"], rechecks_left=left,
               model_version_same=before["model"]["version_hash"] == after["model"]["version_hash"])
    if req.role != "applicant":
        out.update(before_score=before["score_logodds"], after_score=after["score_logodds"],
                   threshold=after["threshold_logodds"])
    return out


@app.get("/api/loans/decisions/{decision_id}/packet")
def loans_packet(decision_id: str, request: Request):
    result, _ = stored(decision_id)
    S.owns_decision(S.anyone(request), result)
    return build_packet(result)


def build_packet(result: dict) -> dict:
    d = result["decision"]
    a = result["source_records"]
    s = next((x for x in d["error_suspects"] if x["matters"]), d["error_suspects"][0] if d["error_suspects"] else None)
    if s is None:
        raise HTTPException(404, "No entry to correct for this decision")
    line = next(t for t in a["bureau"]["tradelines"] if t["tradeline_id"] == s["tradeline_id"])
    return dict(draft=True, synthetic_applicant=True, name=display_name(a), applicant_id=a["applicant_id"],
                decision_id=d["decision_id"], created=datetime.now(timezone.utc).date().isoformat(),
                lender=d["model"]["label"], entry=dict(tradeline_id=s["tradeline_id"], kind=line["kind"],
                                                       field=s["field"], reported=s["observed"],
                                                       evidence_value=s["plausible"]),
                evidence=s["evidence_refs"], effect=s["redecision"]["outcome"], suspect_id=s["suspect_id"],
                rule_id=s["rule_id"], route=["lender grievance desk", "credit bureau"],
                record_hash=d["record_hash"], model_version=d["model"]["version_hash"][:12])


@app.get("/api/loans/decisions/{decision_id}/packet.pdf")
def loans_packet_pdf(decision_id: str, request: Request):
    result, _ = stored(decision_id)
    S.owns_decision(S.anyone(request), result)
    p = build_packet(result)
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title="Correction request (draft)")
    st = getSampleStyleSheet()
    for k in ("Normal", "Title", "Heading2"):
        st[k].fontName = "Times-Roman" if k == "Normal" else "Times-Bold"
    rule_text = {"late_payment": "a late payment is reported, but the bank statement shows the instalment debited on time",
                 "loan_closed": "the loan is reported open, but the bank statement shows it was closed",
                 "card_balance": "the card balance reported is higher than the latest card statement"}
    ev = "; ".join(f"{e.get('month', '')} amount {e.get('amount', e.get('closing_balance', ''))}" for e in p["evidence"])
    story = [Paragraph("Correction request: DRAFT", st["Title"]),
             Paragraph("Synthetic applicant. Draft prepared by Spashta; not sent to any bureau.", st["Normal"]),
             Spacer(1, 12),
             Table([["Applicant", f"{p['name']} ({p['applicant_id']})"], ["Lender", p["lender"]],
                    ["Decision", p["decision_id"]], ["Date", p["created"]],
                    ["Account", f"{p['entry']['tradeline_id']} ({p['entry']['kind'].replace('_', ' ')})"],
                    ["Field", p["entry"]["field"]], ["Reported", str(p["entry"]["reported"])],
                    ["Statement shows", str(p["entry"]["evidence_value"])]],
                   colWidths=[120, 330], style=[("FONT", (0, 0), (-1, -1), "Times-Roman", 11)]),
             Spacer(1, 12), Paragraph("What is wrong", st["Heading2"]),
             Paragraph(f"On my credit record, {rule_text.get(p['rule_id'], 'an entry does not match my bank statement')}.", st["Normal"]),
             Paragraph(f"Evidence from my bank statement: {ev}.", st["Normal"]),
             Spacer(1, 8), Paragraph("Effect", st["Heading2"]),
             Paragraph(f"When the lender's model was re-run on the corrected entry (same model version {p['model_version']}), "
                       f"the outcome was: {p['effect']}.", st["Normal"]),
             Spacer(1, 8), Paragraph("Request", st["Heading2"]),
             Paragraph("Please correct this entry with the credit bureau and reconsider my application. "
                       f"Route: {' then '.join(p['route'])}.", st["Normal"]),
             Spacer(1, 12), Paragraph(f"Record reference: {p['record_hash']}", st["Normal"])]
    doc.build(story)
    return Response(buf.getvalue(), media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="correction-draft-{p["applicant_id"]}.pdf"'})


# ======================================================================== grievances
class TicketReq(BaseModel):
    decision_id: str
    suspect_id: str | None = None
    note: str = ""


@app.post("/api/grievances")
def create_ticket(req: TicketReq, request: Request):
    result, _ = stored(req.decision_id)
    S.owns_decision(S.customer(request), result)
    p = build_packet(result)
    existing = [t for t in store.list_tickets(applicant_id=p["applicant_id"]) if t["status"] != "resolved"
                and t["decision_id"] == req.decision_id]
    if existing:
        return existing[0]
    now = time.time()
    t = dict(ticket_id=store.next_ticket_id(), created=now, updated=now, status="open",
             applicant_id=p["applicant_id"], name=p["name"], decision_id=req.decision_id,
             suspect_id=req.suspect_id or p["suspect_id"], packet=p, note=req.note[:500],
             history=[dict(ts=now, status="open", by="customer")])
    store.save_ticket(t)
    store.emit("ticket_created", dict(ticket_id=t["ticket_id"], applicant_id=t["applicant_id"]))
    return t


@app.get("/api/grievances")
def tickets(request: Request, status: str | None = None, applicant_id: str | None = None):
    p = S.anyone(request)
    if p["role"] == "applicant":
        applicant_id = p["user_id"]
    return store.list_tickets(status=status, applicant_id=applicant_id)


@app.get("/api/grievances/{ticket_id}")
def ticket(ticket_id: str, request: Request):
    p = S.anyone(request)
    t = store.get_ticket(ticket_id)
    if not t or (p["role"] == "applicant" and t["applicant_id"] != p["user_id"]):
        raise HTTPException(404, "Unknown ticket")
    return t


class ResolveReq(BaseModel):
    action: str  # accept | documents | reject
    note: str = ""


@app.post("/api/grievances/{ticket_id}/resolve")
def resolve(ticket_id: str, req: ResolveReq, request: Request):
    p = S.staff(request, ("officer",))
    t = ticket(ticket_id, request)
    S.log_access(p, f"ticket_{req.action}", ticket_id)
    if t["status"] == "resolved":
        raise HTTPException(409, "Already resolved")
    now = time.time()
    if req.action == "accept":
        result, _ = stored(t["decision_id"])
        corrected = apply_suspect(deepcopy(result["source_records"]), result["decision"], t["suspect_id"])
        store.save_applicant(corrected)  # the corrected record becomes the applicant's record
        new = run_loan(corrected, kind="loan")
        t.update(status="resolved", resolution="corrected", new_decision_id=new["decision"]["decision_id"],
                 new_outcome=new["decision"]["outcome"], record_hash=new["decision"]["record_hash"])
    elif req.action == "documents":
        t.update(status="waiting", resolution="documents_requested")
    elif req.action == "reject":
        t.update(status="resolved", resolution="rejected")
    else:
        raise HTTPException(400, "action must be accept, documents or reject")
    t["updated"] = now
    t["history"].append(dict(ts=now, status=t["status"], by="officer", officer=p["user_id"], action=req.action, note=req.note[:500]))
    store.save_ticket(t)
    store.emit("ticket_updated", dict(ticket_id=ticket_id, applicant_id=t["applicant_id"], status=t["status"],
                                      outcome=t.get("new_outcome")))
    return t


# ======================================================================== offers
class OffersReq(BaseModel):
    applicant_id: str
    role: str = "applicant"
    overrides: dict = {}


def offers_profile(a: dict, overrides: dict) -> dict:
    app_ = a["application"]
    h = int(hashlib.sha256(a["applicant_id"].encode()).hexdigest(), 16)
    occ = {"msme_owner": "shop_based"}.get(app_["occupation"], app_["occupation"])
    business = occ in ("shop_based", "home_based")
    p = dict(applicant_id=a["applicant_id"], synthetic_applicant=True, age=int(app_["age"]),
             amount=int(app_["loan_amount"]), monthly_income=int(app_["monthly_income"]),
             months=int(app_["loan_tenure_months"]), gold_value=int((h % 9) * 50000),
             business_months=int(app_["work_tenure_months"]) if business else 0, occupation=occ,
             purpose="business" if business else "personal", willing_to_pledge=True)
    for k, v in overrides.items():
        if k in p and k not in ("applicant_id", "synthetic_applicant"):
            p[k] = v
    return p


@app.post("/api/offers/rank")
def rank_offers_api(req: OffersReq, request: Request):
    _role(req.role)
    p = S.anyone(request)
    if p["role"] == "applicant" and req.applicant_id != p["user_id"]:
        raise HTTPException(403, "You can only see your own record")
    req.role = S.view_role(p, req.role)
    return rank_offers(req)


def rank_offers(req: OffersReq):
    from recs.engine import flip_test, recommend
    _role(req.role)
    a = get_applicant(req.applicant_id)
    p = offers_profile(a, req.overrides)
    try:
        r = recommend(p)
    except ValueError as e:
        raise HTTPException(422, f"Invalid offers profile: {e}")
    r["profile"] = p
    r["name"] = display_name(a)
    if req.role == "auditor":
        r["flip_test"] = flip_test(p)
    return r


@app.get("/api/offers/audit")
def offers_audit(request: Request, limit: int = 400):
    """Steering flip test across sample applicants (auditor)."""
    S.staff(request, ("analyst", "auditor"))
    from recs.engine import flip_test, recommend
    idx = applicant_index()["items"][:limit]
    n = flagged = flips = 0
    extra = []
    for r in idx:
        a = get_applicant(r["applicant_id"])
        p = offers_profile(a, {})
        try:
            rec = recommend(p)
        except ValueError:
            continue
        n += 1
        if rec["steering_flag"]:
            flagged += 1
            extra.append(rec["extra_cost_inr"] or 0)
        if flip_test(p)["top_changed"]:
            flips += 1
    return dict(applicants=n, steering_flagged=flagged, top_changed_by_occupation=flips,
                median_extra_cost_inr=float(np.median(extra)) if extra else 0.0)


# ======================================================================== fraud (pluggable)
def fraud_api():
    import importlib
    return importlib.import_module("fraud.xai.api")


def fraud_ready() -> bool:
    try:
        m = fraud_api()
        return bool(getattr(m, "ready", lambda: True)())
    except Exception:
        return False


@app.get("/api/fraud/{path:path}")
def fraud_get(path: str, request: Request):
    S.anyone(request)
    if not fraud_ready():
        raise HTTPException(503, "Fraud engine not connected yet")
    return fraud_api().handle("GET", path, {})


@app.post("/api/fraud/{path:path}")
def fraud_post(path: str, body: dict, request: Request):
    S.anyone(request)
    if not fraud_ready():
        raise HTTPException(503, "Fraud engine not connected yet")
    return fraud_api().handle("POST", path, body)


# ======================================================================== record
@app.get("/api/record")
def record(request: Request, limit: int = 50):
    S.staff(request)
    recs = L.chain().read_all()
    out = [dict(seq=r["seq"], ts=r["ts"], hash=r["hash"], prev_hash=r["prev_hash"], flow=r["body"].get("flow"),
                decision_id=r["body"].get("decision_id"), applicant_id=r["body"].get("applicant_id"),
                outcome=r["body"].get("outputs", {}).get("outcome"),
                model=(r["body"].get("model_version_hash") or "")[:12]) for r in recs[-limit:]]
    return dict(n=len(recs), items=list(reversed(out)))


@app.post("/api/record/verify")
def record_verify(request: Request):
    S.staff(request)
    ok, bad = L.chain().verify()
    return dict(intact=ok, first_bad=bad, n=len(L.chain().read_all()))


@app.post("/api/record/{seq}/replay")
def record_replay(seq: int, request: Request):
    S.log_access(S.staff(request, ("officer", "auditor")), "replay", seq)
    recs = L.chain().read_all()
    if not 0 <= seq < len(recs):
        raise HTTPException(404, "Unknown record")
    return dict(seq=seq, **L.replay(recs[seq]["hash"]))


@app.post("/api/record/tamper-demo")
def tamper_demo(request: Request):
    S.log_access(S.staff(request, ("auditor",)), "tamper_demo")
    """Copies the log, changes one byte in one record of the COPY, and verifies the copy."""
    src = L.chain().path
    lines = src.read_text(encoding="utf-8").splitlines()
    if len(lines) < 2:
        raise HTTPException(409, "Need at least 2 records")
    i = len(lines) // 2
    rec = json.loads(lines[i])
    before = rec["body"].get("outputs", {}).get("score_logodds")
    s = lines[i]
    pos = s.find('"score_logodds":') + len('"score_logodds":') + 2
    ch = s[pos]
    s = s[:pos] + ("1" if ch != "1" else "2") + s[pos + 1:]
    copy = src.with_name("tamper-demo-copy.jsonl")
    copy.write_text("\n".join(lines[:i] + [s] + lines[i + 1:]) + "\n", encoding="utf-8")
    ok, bad = RecordChain(copy).verify()
    copy.unlink(missing_ok=True)
    return dict(changed_record=i, original_score=before, copy_intact=ok, first_bad=bad,
                real_log_intact=L.chain().verify()[0])


# ======================================================================== bank overview, models, report
@app.get("/api/overview")
def overview(request: Request):
    S.staff(request)
    recent = store.recent_decisions(200)
    loans = [r for r in recent if r["kind"] == "loan"]
    denied = [r for r in loans if r["body"]["decision"]["outcome"] == "denied"]
    with_conf = [r for r in denied if any(x["status"] == "confirmed" for x in r["body"]["decision"]["reasons"])]
    errors = [r for r in denied if any(x["matters"] for x in r["body"]["decision"]["error_suspects"])]
    open_t = store.list_tickets(status="open") + store.list_tickets(status="waiting")
    ok, bad = L.chain().verify()
    idx = _index or {}
    return dict(decisions=len(loans), denied=len(denied), with_confirmed_driver=len(with_conf),
                error_suspects_matter=len(errors), open_tickets=len(open_t),
                rechecks=len([r for r in recent if r["kind"] == "recheck"]),
                record=dict(intact=ok, first_bad=bad, n=len(L.chain().read_all())),
                population=dict(n=idx.get("n"), denied=idx.get("denied"), flagged=idx.get("flagged")),
                recent=[dict(decision_id=r["decision_id"], applicant_id=r["applicant_id"], kind=r["kind"],
                             outcome=r["body"]["decision"]["outcome"], created=r["created"],
                             name=display_name(r["body"]["source_records"]),
                             confirmed=sum(x["status"] == "confirmed" for x in r["body"]["decision"]["reasons"]),
                             error=any(x["matters"] for x in r["body"]["decision"]["error_suspects"]))
                        for r in recent[:25]])


class CompareReq(BaseModel):
    decision_id: str
    role: str = "officer"


_compare: dict = {}


@app.post("/api/loans/compare")
def loans_compare(req: CompareReq, request: Request):
    """Officer cross-check: KernelSHAP and LIME on M1, the challenger model, fix robustness, extra screens."""
    S.log_access(S.staff(request), "cross_check", req.decision_id)
    if req.decision_id in _compare:
        return _compare[req.decision_id]
    result, _ = stored(req.decision_id)
    src = result["source_records"]
    x = encode([to_model_row(src)])[0]
    with L.lock:
        out = C.compare_decision(L.engine(), src, x, result["decision"])
    _compare[req.decision_id] = out
    return out


@app.get("/api/compare/summary")
def compare_summary(request: Request):
    S.staff(request)
    """Population-level comparison: M1 vs the challenger and baseline, and the SHAP/LIME benchmark."""
    return dict(challenger=C.challenger_meta(), bench=C.bench_report())


@app.get("/api/models")
def models(request: Request):
    S.staff(request)
    meta = json.loads((data_api.OUT / "m1_meta.json").read_text())
    return [dict(id="M1", flow="loans", label=meta["label"], adapter="ONNX (counted socket)", sha256=meta["sha256"],
                 threshold_logodds=meta["threshold_logodds"], approval_rate=meta["approval_rate_calib"],
                 n_train=meta["n_train"], inputs=len(load_schema().input_names)),
            *([dict(id="M2", flow="loans", label=cm["label"], adapter="joblib (counted socket), comparison only",
                     sha256=cm["sha256"], threshold_prob=cm["models"]["M2"]["threshold_prob"],
                     approval_rate=cm["models"]["M2"]["approval"], n_train=cm["n_train"],
                     inputs=len(load_schema().input_names),
                     note="Challenger from the shap branch recipe (XGBoost + LightGBM + MLP stack). Never decides; "
                          "used to show where another equally accurate model would decide differently.")]
              if (cm := C.challenger_meta()) else []),
            dict(id="R3", flow="offers", label="Platform ranker (fixture)", adapter="in-process",
                 note="adds +0.9 to the gold loan for home-based applicants; compared against the disclosed metric"),
            dict(id="F1", flow="fraud", label="Payment risk model", adapter="in-process",
                 connected=fraud_ready())]


_report: dict = {}
_report_lock = threading.Lock()


def compute_report(n_denials: int = 60) -> dict:
    from loans.eval.demo import evaluate
    t0 = time.perf_counter()
    det = evaluate()
    idx = [r for r in applicant_index()["items"] if r["denied"]][:n_denials]
    conf_any = cand = cand_conf = 0
    rows, secs, many_small = [], [], 0
    for r in idx:
        a = data_api.get_applicant(r["applicant_id"])
        eng = L.engine()
        with L.lock:
            t = time.perf_counter()
            d = eng.explain_applicant(a, decision_id=f"report-{r['applicant_id']}")
            secs.append(time.perf_counter() - t)
        rows.append(sum(d["rows_by_step"].values()))
        cand += len(d["reasons"])
        c = sum(x["status"] == "confirmed" for x in d["reasons"])
        cand_conf += c
        conf_any += c > 0
        many_small += "many_small_factors" in d["flags"]
    meta = json.loads((data_api.OUT / "m1_meta.json").read_text())
    return dict(computed=datetime.now(timezone.utc).isoformat(timespec="seconds"),
                model=dict(name=meta["name"], sha256=meta["sha256"][:12], approval_rate=meta["approval_rate_calib"]),
                detector=det, denials_explained=len(idx),
                confirmed_driver_rate=conf_any / max(1, len(idx)), candidates_confirmed=cand_conf / max(1, cand),
                many_small_factors=many_small,
                rows_p50=float(np.percentile(rows, 50)) if rows else None,
                rows_p95=float(np.percentile(rows, 95)) if rows else None,
                seconds_p50=float(np.percentile(secs, 50)) if secs else None,
                seconds_p95=float(np.percentile(secs, 95)) if secs else None,
                runtime_s=round(time.perf_counter() - t0, 1),
                scripts=["python -m loans.eval.demo", "GET /api/report?refresh=1"])


@app.get("/api/report")
def report(request: Request, refresh: bool = False):
    S.staff(request)
    cache = data_api.OUT / "app_report.json"
    with _report_lock:
        if not refresh:
            if _report:
                return _report
            if cache.exists():
                _report.update(json.loads(cache.read_text()))
                return _report
        r = compute_report()
        _report.clear()
        _report.update(r)
        cache.write_text(json.dumps(r))
        return r


# ======================================================================== events
@app.get("/api/events")
def events(request: Request, since: int = 0):
    p = S.anyone(request)
    evs = store.events_since(since)
    if p["role"] == "applicant":  # a customer only hears about their own record
        for e in evs:
            if e["body"].get("applicant_id") not in (None, p["user_id"]):
                e["kind"], e["body"] = "other", {}
    return evs


@app.get("/api/security/overview")
def security_overview(request: Request):
    p = S.staff(request, ("auditor",))
    S.log_access(p, "view_access_log")
    return dict(access_log=S.access_log(), sessions=S.active_sessions(), model_integrity=S.model_integrity(),
                settings=dict(otp_seconds=S.OTP_TTL, otp_tries=S.OTP_TRIES, lock_after=S.LOCK_AFTER,
                              lock_minutes=S.LOCK_FOR // 60, idle_minutes={k: v // 60 for k, v in S.IDLE.items()},
                              demo_codes_on_screen=S.DEMO))


@app.exception_handler(RuntimeError)
def runtime_error(_, exc):
    return JSONResponse(status_code=500, content={"detail": str(exc)})
