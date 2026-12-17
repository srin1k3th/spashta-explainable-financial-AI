"""Applicant signing, banker review, and role-filtered diagnostics."""
import asyncio
import hashlib
import json
import secrets
import time

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, Field
from typing import Literal

from api.credit import application_row
from api.loan import analysis, programs, workflow as wf
from data.credit import persona
from engine.record.store import digest


class Preview(wf.Terms):
    fixture: Literal["meena", "arjun", "farida"] = "meena"
    purpose: Literal["home_repair", "education", "medical", "business", "wedding", "other"] = "other"
    gold_value: int = Field(default=0, ge=0, le=1000000)
    willing_to_pledge: bool = False
    monthly_income: float = Field(ge=1, le=300000)
    work_tenure_months: int = Field(ge=0, le=600)


class Check(wf.Terms):
    correction: str | None = Field(default=None, max_length=64)
    income_proof: int | None = Field(default=None, ge=0, le=3)


class Consult(BaseModel):
    program_id: str = Field(max_length=40)
    case_id: str | None = Field(default=None, max_length=32)
    note: str = Field(default="", max_length=1000)


class ConsultOutcome(BaseModel):
    outcome: Literal["enrolled", "not_interested", "follow_up"]
    note: str = Field(min_length=1, max_length=1000)


def latest_profile(demo, owner):
    return max((case for case in demo.cases.values() if case["owner"] == owner), default=None,
               key=lambda case: case["created_at"])


def entry(case, revision=None):
    if revision is None or revision == case["revision"]:
        return case
    found = next((item for item in case["history"] if item["revision"] == revision), None)
    if found is None:
        raise HTTPException(404, "Revision not found.")
    return found


def scored(case):
    if not case.get("result") or case["status"] != "scored":
        raise HTTPException(409, "Wait until the explanations are complete.")
    return case["result"]


def bank_action(demo, sid, action, target):
    demo.security.event("banker", sid, action, target)


def application_inputs(demo, owner):
    from api.credit import form_data
    case = latest_profile(demo, owner)
    return case["inputs"] if case else form_data(persona("meena"))["example"]


def packet(case):
    result = scored(case)
    findings = result.get("findings", [])
    if not findings:
        raise HTTPException(404, "No supported correction is recorded for this revision.")
    item = findings[0]
    return dict(draft=True, synthetic=True, ref=case["reference"], revision=case["revision"],
                entry={key: item[key] for key in ("field", "source", "reported", "correction", "evidence_ref",
                                                "changes_recommendation", "below_cutoff")},
                model=result["version"], route="In-app grievance desk")


def record_rows(db, subject=None):
    query = "SELECT rowid, session, subject, action, payload, previous, digest FROM event"
    if subject is not None:
        return db.execute(query + " WHERE subject=? ORDER BY rowid", (subject,)).fetchall()
    return db.execute(query + " ORDER BY rowid").fetchall()


def verify(rows):
    parent = ""
    for seq, actor, subject, action, payload, previous, signature in rows:
        if parent != previous or digest(parent, [actor, subject, action, payload]) != signature:
            return {"intact": False, "first_bad": seq, "n": len(rows)}
        parent = signature
    return {"intact": True, "first_bad": None, "n": len(rows)}


def install(require, require_auditor):
    api = APIRouter()

    @api.post("/lan/applicant/quote")
    async def quote(body: wf.Terms, request: Request, product: Literal["personal", "gold", "msme", "card"] = "personal"):
        require(request, "applicant")
        return wf.quote(body.amount, body.months, product)

    @api.post("/lan/applicant/offers")
    async def offers(body: Preview, request: Request):
        require(request, "applicant")
        from api.credit import form_data
        inputs = form_data(persona(body.fixture))["example"]
        inputs.update(loan_amount=body.amount, loan_tenure_months=body.months,
                      monthly_income=body.monthly_income, work_tenure_months=body.work_tenure_months)
        return wf.offers_for(inputs, body.purpose, body.gold_value, body.willing_to_pledge)

    @api.post("/lan/applicant/sign")
    async def sign(body: wf.Draft, request: Request):
        demo, owner = require(request, "applicant")
        old = demo.get_case(body.case_id, owner) if body.case_id else None
        if old:
            demo.can_rescore(old, body.revision)
        draft = wf.prepared_draft(body, old)
        return demo.challenges.start(owner, "sign", body.case_id, draft)

    @api.post("/lan/applicant/applications", status_code=202)
    async def submit(body: wf.Code, request: Request):
        demo, owner = require(request, "applicant")
        old = next((case for case in demo.cases.values()
                    if case["owner"] == owner and case["requests"][0] == body.request_id), None)
        if old is not None:
            return {"id": old["id"], "revision": 1}
        draft = demo.challenges.verify(owner, "sign", None, body)
        if draft["request_id"] != body.request_id:
            raise HTTPException(409, "The code belongs to another application request.")
        result = demo.queue(owner, draft["inputs"], body.request_id, online=wf.signed_record(draft))
        demo.challenges.finish(body)
        return result

    @api.post("/lan/applicant/{case_id}/rescore", status_code=202)
    async def rescore(case_id: str, body: wf.Code, request: Request):
        demo, owner = require(request, "applicant")
        case = demo.get_case(case_id, owner)
        if body.request_id in case["requests"]:
            return {"id": case_id, "revision": case["requests"].index(body.request_id) + 1}
        draft = demo.challenges.verify(owner, "sign", case_id, body)
        if draft["request_id"] != body.request_id:
            raise HTTPException(409, "The code belongs to another application request.")
        demo.can_rescore(case, draft["revision"])
        result = demo.queue(owner, draft["inputs"], body.request_id, case, wf.signed_record(draft))
        demo.challenges.finish(body)
        return result

    @api.post("/lan/applicant/{case_id}/accept-code")
    async def accept_code(case_id: str, request: Request):
        demo, owner = require(request, "applicant")
        case = demo.get_case(case_id, owner)
        online = case.get("online")
        if case["decision"] != "approved" or not online or online["acceptance"] or not wf.consent_valid(online):
            raise HTTPException(409, "This offer cannot be accepted.")
        return demo.challenges.start(owner, "accept", case_id, case["revision"])

    @api.post("/lan/applicant/{case_id}/accept")
    async def accept(case_id: str, body: wf.Code, request: Request):
        demo, owner = require(request, "applicant")
        case = demo.get_case(case_id, owner)
        online = case.get("online")
        if online and online["acceptance"]:
            return online["acceptance"]
        revision = demo.challenges.verify(owner, "accept", case_id, body)
        if revision != case["revision"] or case["decision"] != "approved" or not online or not wf.consent_valid(online):
            raise HTTPException(409, "This offer cannot be accepted.")
        acceptance = dict(at=wf.iso(), cooling_off_ends=wf.iso(time.time() + 86400 * wf.COOLING_DAYS), simulated=True)
        online = {**wf.event_time(online, "Offer accepted"), "acceptance": acceptance}
        demo.update(case, "offer_accepted", online=online)
        demo.challenges.finish(body)
        return acceptance

    @api.post("/lan/applicant/{case_id}/consents/{key}/withdraw")
    async def withdraw(case_id: str, key: str, request: Request):
        demo, owner = require(request, "applicant")
        case = demo.get_case(case_id, owner)
        online = case.get("online")
        consent = online["consents"].get(key) if online else None
        if not consent or not consent["given"]:
            raise HTTPException(404, "Consent not found.")
        if not consent["withdrawn"]:
            if key in wf.REQUIRED and case["status"] in ("queued", "scoring"):
                raise HTTPException(409, "Wait for the current scoring run to finish.")
            consents = {**online["consents"], key: {**consent, "withdrawn": wf.iso()}}
            demo.update(case, "consent_withdrawn", online={**wf.event_time(online, "Consent withdrawn: " + key),
                                                          "consents": consents})
        return {"withdrawn": True}

    @api.get("/lan/applicant/{case_id}/packet.pdf")
    async def packet_pdf(case_id: str, request: Request):
        demo, owner = require(request, "applicant")
        draft = packet(demo.get_case(case_id, owner))
        item = draft["entry"]
        data = await asyncio.to_thread(wf.packet_pdf, [
            "Synthetic case | In-app grievance desk",
            f"Application {draft['ref']} | Revision {draft['revision']}",
            f"Entry: {item['field']}",
            f"Reported value: {item['reported']} | Statement evidence suggests: {item['correction']}",
            f"Evidence: {item['source']} ({item['evidence_ref']})",
            "On the recorded model this correction " + ("would change" if item["changes_recommendation"]
                                                        else "would leave in place") + " the recommendation.",
            f"Recorded model: {draft['model']}",
            "Draft for review. It is not submitted to an external bureau.",
        ])
        return Response(data, media_type="application/pdf",
                        headers={"Content-Disposition": f'attachment; filename="{draft["ref"]}-correction.pdf"'})

    @api.post("/lan/applicant/{case_id}/check")
    async def check(case_id: str, body: Check, request: Request):
        demo, owner = require(request, "applicant")
        case = demo.get_case(case_id, owner)
        result = scored(case)
        if not wf.consent_valid(case.get("online")):
            raise HTTPException(409, "A required consent was withdrawn.")
        if len(case["checks"]) >= 5:
            raise HTTPException(429, "All five checks for this revision have been used.")
        changed = {**case["inputs"], "loan_amount": body.amount, "loan_tenure_months": body.months}
        if body.income_proof is not None:
            changed["income_proof"] = body.income_proof
        if body.correction:
            item = next((item for item in result.get("findings", []) if item["field"] == body.correction), None)
            if not item:
                raise HTTPException(404, "Source evidence for this correction was not found.")
            changed[item["field"]] = item["correction"]
        row = application_row(changed)
        version = result["version"]
        original_revision = case["revision"]
        # Reserve in the database before the asynchronous replay to enforce the limit across concurrent requests.
        check_id = secrets.token_hex(8)
        demo.update(case, "what_if_started", checks=[*case["checks"], {"id": check_id, "status": "running"}])
        try:
            model = await demo.version(version)
            probability = float((await asyncio.to_thread(model[0], [row]))[0])
        except Exception:
            demo.finish_check(case_id, original_revision, check_id, None)
            raise
        view = dict(below_cutoff=probability < model[1], same_model=True,
                    quote=wf.quote(body.amount, body.months, (case.get("online") or {}).get("offer", "personal")),
                    correction=body.correction)
        demo.finish_check(case_id, original_revision, check_id, view)
        return view

    @api.get("/lan/applicant/programs")
    async def customer_programs(request: Request):
        demo, owner = require(request, "applicant")
        return programs.customer_view(programs.recommend(application_inputs(demo, owner)))

    @api.post("/lan/applicant/consults", status_code=201)
    async def consult(body: Consult, request: Request):
        demo, owner = require(request, "applicant")
        if body.program_id not in programs.BY_ID:
            raise HTTPException(404, "Program not found.")
        case = demo.get_case(body.case_id, owner) if body.case_id else latest_profile(demo, owner)
        profile = case["inputs"] if case else application_inputs(demo, owner)
        recommendation = programs.recommend(profile)
        if body.program_id not in recommendation["shown"]:
            raise HTTPException(409, "This program is not currently suggested for this profile.")
        existing = next((item for item in demo.consults.values() if item["owner"] == owner
                         and item["program_id"] == body.program_id and item["status"] == "open"), None)
        if existing:
            return demo.consult_view(existing, "applicant")
        item = dict(id=secrets.token_hex(8), owner=owner, program_id=body.program_id,
                    reference=case["reference"] if case else None, status="open", outcome=None, note=body.note.strip(),
                    history=[{"at": wf.iso(), "step": "Requested"}], profile=profile)
        demo.save_consult(item, "consult_requested")
        return demo.consult_view(item, "applicant")

    @api.post("/lan/banker/consults/{consult_id}")
    async def resolve(consult_id: str, body: ConsultOutcome, request: Request):
        demo, actor = require(request, "banker")
        item = demo.consults.get(consult_id)
        if not item:
            raise HTTPException(404, "Consultation not found.")
        if item["status"] != "open":
            raise HTTPException(409, "This consultation is closed.")
        if not body.note.strip():
            raise HTTPException(422, "Enter a review note.")
        updated = {**item, "outcome": body.outcome, "status": "open" if body.outcome == "follow_up" else "closed",
                   "history": [*item["history"], {"at": wf.iso(), "step": body.outcome, "note": body.note.strip()}]}
        bank_action(demo, actor, "consult_reviewed", consult_id)
        demo.save_consult(updated, "consult_reviewed")
        return demo.consult_view(updated, "banker")

    @api.get("/lan/banker/{case_id}/programs")
    async def officer_programs(case_id: str, request: Request):
        demo, actor = require(request, "banker")
        case = demo.get_case(case_id)
        bank_action(demo, actor, "view_programs", case_id)
        return programs.officer_view(programs.recommend(case["inputs"]))

    @api.get("/lan/banker/{case_id}/details")
    async def case_details(case_id: str, request: Request):
        demo, actor = require(request, "banker")
        case = demo.get_case(case_id)
        bank_action(demo, actor, "view_application", case_id)
        return {"applicant": demo.case_view(case, "applicant"), "banker": demo.case_view(case, "banker")}

    @api.get("/lan/banker/risk-book")
    async def risk_book(request: Request, band: Literal["low", "watch", "high"] = "watch",
                        limit: int = 10, offset: int = 0):
        demo, actor = require(request, "banker")
        if not 1 <= limit <= 50 or offset < 0:
            raise HTTPException(422, "Invalid page size or offset.")
        active = demo.active
        if active is None:
            raise HTTPException(503, "Train the ensemble to browse the risk book.")
        bank_action(demo, actor, "view_risk_book", band)
        return await demo.worker(analysis.risk_book, active, band, limit, offset)

    @api.get("/lan/banker/risk-book/{index}")
    async def risk_book_case(index: int, request: Request, version: str):
        demo, actor = require(request, "banker")
        if not 0 <= index < 10000:
            raise HTTPException(404, "Synthetic borrower not found.")
        active = await demo.version(version)
        bank_action(demo, actor, "view_risk_book_case", str(index))
        return await demo.worker(analysis.risk_case, active, await demo.reference(active), index)

    @api.get("/lan/banker/{case_id}/risk")
    async def risk(case_id: str, request: Request):
        demo, actor = require(request, "banker")
        case = demo.get_case(case_id)
        result = scored(case)
        bank_action(demo, actor, "view_default_risk", case_id)
        model = await demo.version(result["version"])
        row = application_row(case["inputs"])
        diagnostics = await demo.worker(analysis.driver_analysis, row, model, await demo.reference(model))
        diagnostics["groups"] = [g if not g["sensitive"] else {"name": g["name"], "sensitive": True}
                                 for g in diagnostics["groups"]]
        return diagnostics

    @api.get("/lan/banker/{case_id}/compare")
    async def compare(case_id: str, request: Request):
        demo, actor = require(request, "banker")
        case = demo.get_case(case_id)
        result = scored(case)
        bank_action(demo, actor, "compare_models", case_id)
        model = await demo.version(result["version"])
        return await demo.worker(analysis.compare_application, application_row(case["inputs"]), model)

    @api.get("/lan/banker/{case_id}/record")
    async def decision_record(case_id: str, request: Request):
        demo, actor = require(request, "banker")
        demo.get_case(case_id)
        bank_action(demo, actor, "view_record", case_id)
        return {"chain": verify(record_rows(demo.db)), "events": [
            dict(seq=seq, action=action, digest=signature, revision=json.loads(payload).get("revision"))
            for seq, _, _, action, payload, _, signature in record_rows(demo.db, case_id)
        ]}

    @api.post("/lan/banker/{case_id}/replay")
    async def replay(case_id: str, request: Request, revision: int | None = None):
        demo, actor = require(request, "banker")
        case = demo.get_case(case_id)
        historical = entry(case, revision)
        stored = scored(historical)
        bank_action(demo, actor, "replay", case_id)
        model = await demo.version(stored["version"])
        row = application_row(historical["inputs"])
        probability = float((await demo.worker(model[0], [row]))[0])
        return dict(version=stored["version"], revision=historical["revision"],
                    probability=probability, matches=abs(probability - stored["probability"]) < 1e-6)

    @api.get("/lan/banker/report")
    async def report(request: Request, refresh: bool = False):
        demo, actor = require(request, "banker")
        bank_action(demo, actor, "view_report", "")
        if demo.active is None:
            raise HTTPException(503, "Train the ensemble to compute a report.")
        return await demo.report(refresh)

    @api.get("/lan/banker/records")
    async def records(request: Request):
        demo, actor = require(request, "banker")
        bank_action(demo, actor, "view_decision_records", "")
        rows = record_rows(demo.db)
        events = []
        for seq, _, target, action, raw, previous, signature in reversed(rows[-80:]):
            data = json.loads(raw)
            case = demo.cases.get(target)
            result = data.get("result") or {}
            events.append(dict(seq=seq, action=action, target=target, digest=signature, previous=previous,
                               ref=case["reference"] if case else target,
                               revision=data.get("revision"), status=data.get("decision") or data.get("status"),
                               model=result.get("version"), replayable=action == "scored" and bool(result.get("version")),
                               at=data.get("updated_at") or data.get("at")))
        return {"chain": verify(rows), "events": events}

    @api.get("/lan/auditor/overview")
    async def audit_overview(request: Request):
        demo, actor = require_auditor(request)
        demo.security.event("auditor", actor, "view_access_log")
        overview = demo.security.overview()
        active = demo.db.execute("SELECT blob, report FROM demo_model WHERE id=1").fetchone()
        overview["model"] = dict(expected=json.loads(active[1])["sha256"],
                                 actual=hashlib.sha256(active[0]).hexdigest()) if active else None
        overview["chain"] = verify(record_rows(demo.db))
        return overview

    @api.get("/lan/auditor/{case_id}/risk")
    async def risk_audit(case_id: str, request: Request):
        demo, actor = require_auditor(request)
        case = demo.get_case(case_id)
        result = scored(case)
        demo.security.event("auditor", actor, "view_restricted_risk", case_id)
        model = await demo.version(result["version"])
        row = application_row(case["inputs"])
        comparison = await demo.worker(analysis.driver_analysis, row, model, await demo.reference(model))
        return {"review": comparison, "sensitive_shap": [item for item in result["shap"]["terms"] if item["sensitive"]]}

    @api.post("/lan/auditor/tamper-demo")
    async def tamper(request: Request):
        demo, actor = require_auditor(request)
        rows = record_rows(demo.db)
        if not rows:
            raise HTTPException(409, "Score a synthetic application first.")
        copy = list(rows)
        seq, sid, subject, action, payload, previous, signature = copy[0]
        altered = json.loads(payload)
        altered["tamper_demo"] = True
        copy[0] = (seq, sid, subject, action, json.dumps(altered), previous, signature)
        demo.security.event("auditor", actor, "verify_copy", str(seq))
        return {"real": verify(rows), "copy": verify(copy)}

    return api
