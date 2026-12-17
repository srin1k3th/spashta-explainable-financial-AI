"""Loan disclosure, signed requests and deterministic synthetic evidence."""
from datetime import datetime, timezone
import hmac
import secrets
import time
from typing import Literal

from fastapi import HTTPException
from pydantic import BaseModel, Field

from api.credit import EXCLUDED, application_row
from data.credit import FIELDS, persona

CONSENTS = {
    "bureau": "Use the synthetic credit record to assess this application.",
    "statement": "Use the synthetic statement to assess income and check discrepancies.",
    "processing": "Process this synthetic application and keep its decision record.",
    "updates": "Show application updates in my selected language.",
}
REQUIRED = {"bureau", "statement", "processing"}
PURPOSES = ("home_repair", "education", "medical", "business", "wedding", "other")
SENSITIVE = {FIELDS[index] for index in EXCLUDED}
CONSENT_VERSION = "LAN-1"
COOLING_DAYS = 3


class Terms(BaseModel):
    amount: int = Field(ge=25000, le=1000000)
    months: int = Field(ge=6, le=60)


class Draft(BaseModel):
    inputs: dict[str, float] = Field(max_length=18)
    request_id: str = Field(min_length=1, max_length=80)
    purpose: Literal["home_repair", "education", "medical", "business", "wedding", "other"] = "other"
    consents: dict[str, bool] = Field(max_length=4)
    case_id: str | None = Field(default=None, max_length=32)
    revision: int | None = None
    fixture: Literal["meena", "arjun", "farida"] = "meena"
    offer: Literal["personal", "gold", "msme", "card"] = "personal"
    gold_value: int = Field(default=0, ge=0, le=1000000)
    willing_to_pledge: bool = False


class Code(BaseModel):
    challenge_id: str = Field(min_length=32, max_length=32)
    code: str = Field(pattern=r"^\d{6}$")
    request_id: str = Field(min_length=1, max_length=80)


def iso(when=None):
    return datetime.fromtimestamp(when if when is not None else time.time(), tz=timezone.utc).isoformat(timespec="seconds")


def quote(amount, months, product="personal"):
    """The main-1 reducing-balance quote, including the fee in the APR."""
    from api.loan.offers import PRODUCTS
    annual, fee = PRODUCTS[product]
    monthly = annual / 1200
    payment = amount * monthly / (1 - (1 + monthly) ** -months)
    net = amount - fee
    lo, hi = 1e-9, 1.0
    for _ in range(55):
        rate = (lo + hi) / 2
        if payment * (1 - (1 + rate) ** -months) / rate > net:
            lo = rate
        else:
            hi = rate
    total = payment * months
    return dict(product=product, amount_inr=int(amount), months=int(months), rate_pct=annual,
                emi_inr=round(payment, 2), fee_inr=fee, net_disbursed_inr=int(net),
                interest_inr=round(total - amount, 2), total_repayable_inr=round(total + fee, 2),
                apr_pct=round(1200 * (lo + hi) / 2, 2))


def disclosure(inputs, product="personal"):
    return dict(quote(int(inputs["loan_amount"]), int(inputs["loan_tenure_months"]), product),
                lender="Spashta synthetic bank", synthetic=True, cooling_off_days=COOLING_DAYS,
                grievance="Use the in-app grievance desk.",
                recovery="Simulated terms. No money is disbursed.")


def prepared_draft(draft, previous):
    application_row(draft.inputs)
    inputs = draft.inputs
    if not inputs["loan_amount"].is_integer():
        raise HTTPException(422, "Enter a whole-rupee loan amount.")
    if set(draft.consents) - CONSENTS.keys() or not all(draft.consents.get(key) for key in REQUIRED):
        raise HTTPException(422, "Select each required consent.")
    if previous:
        if previous.get("online") and draft.fixture != previous["online"]["fixture"]:
            raise HTTPException(422, "A rescore uses the source record of the current application.")
        baseline = previous["inputs"]
    else:
        baseline = dict(zip(FIELDS, persona(draft.fixture), strict=True))
    if any(inputs[key] != baseline[key] for key in SENSITIVE):
        raise HTTPException(422, "Sensitive profile fields are fixed for this application.")
    if draft.offer != "personal" or previous:
        selected = next(item for item in offers_for(inputs, draft.purpose, draft.gold_value,
                                                    draft.willing_to_pledge)["offers"] if item["id"] == draft.offer)
        if draft.offer != "personal" and (not selected["eligible"] or
                                           (draft.offer == "gold" and not draft.willing_to_pledge)):
            raise HTTPException(422, "This offer is unavailable for the submitted terms.")
    return draft.model_dump()


def signed_record(draft, channel="online"):
    now = iso()
    return dict(fixture=draft["fixture"], purpose=draft["purpose"], offer=draft["offer"],
                gold_value=draft["gold_value"], willing_to_pledge=draft["willing_to_pledge"],
                signed_at=now, channel=channel, consents={
                    key: {"given": bool(draft["consents"].get(key)), "version": CONSENT_VERSION,
                          "wording": wording, "at": now, "withdrawn": None}
                    for key, wording in CONSENTS.items()
                }, quote=disclosure(draft["inputs"], draft["offer"]), acceptance=None,
                timeline=[{"step": "Signed and submitted", "at": now}])


def event_time(online, step):
    return {**online, "timeline": [*online["timeline"], {"step": step, "at": iso()}]}


def consent_valid(online):
    return not online or all(online["consents"][key]["given"] and not online["consents"][key]["withdrawn"]
                             for key in REQUIRED)


class Challenges:
    def __init__(self, key):
        self.key = key
        self.pending = {}

    def digest(self, challenge_id, code):
        return hmac.digest(self.key, f"{challenge_id}:{code}".encode(), "sha256")

    def start(self, actor, purpose, binding, payload):
        now = time.time()
        self.pending = {k: v for k, v in self.pending.items() if v["expires"] > now}
        owner = (actor, purpose, binding)
        for key in [key for key, value in self.pending.items() if value["owner"] == owner]:
            del self.pending[key]
        if len(self.pending) >= 200:
            raise HTTPException(429, "Too many pending codes. Try again shortly.")
        challenge_id = secrets.token_hex(16)
        code = f"{secrets.randbelow(1000000):06d}"
        self.pending[challenge_id] = dict(owner=owner, expires=now + 180, remaining=3,
                                           digest=self.digest(challenge_id, code), payload=payload)
        return {"challenge_id": challenge_id, "demo_code": code, "expires_in": 180}

    def get(self, actor, purpose, binding, challenge_id):
        challenge = self._get(actor, purpose, binding, challenge_id)
        return challenge["payload"]

    def _get(self, actor, purpose, binding, challenge_id):
        challenge = self.pending.get(challenge_id)
        if not challenge or challenge["expires"] <= time.time() or challenge["owner"] != (actor, purpose, binding):
            raise HTTPException(400, "This confirmation code has expired or belongs to a different request.")
        return challenge

    def verify(self, actor, purpose, binding, request):
        challenge = self._get(actor, purpose, binding, request.challenge_id)
        if not hmac.compare_digest(challenge["digest"], self.digest(request.challenge_id, request.code)):
            challenge["remaining"] -= 1
            if not challenge["remaining"]:
                del self.pending[request.challenge_id]
            raise HTTPException(400, "Incorrect confirmation code.")
        return challenge["payload"]

    def finish(self, request):
        self.pending.pop(request.challenge_id, None)


# Evidence is supplied by the seeded synthetic demo record, independently of the scoring result.
# A finding requires the originally reported value to match the current application.
EVIDENCE = {
    "meena": (("max_dpd_12m", 75, 0, "Bureau payment entry vs matching on-time statement debit", "EMI-03"),),
    "arjun": (("enquiries_6m", 2, 1, "Two bureau enquiries share a date and lender reference", "ENQ-11"),),
    "farida": (),
}


def evidence_findings(inputs, fixture):
    return [dict(field=field, reported=reported, correction=corrected, source=source, evidence_ref=ref)
            for field, reported, corrected, source, ref in EVIDENCE.get(fixture, ()) if inputs.get(field) == reported]


def packet_pdf(draft):
    """Render the recorded evidence and model recheck as a customer-facing letter."""
    from io import BytesIO
    from xml.sax.saxutils import escape

    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    entry = draft["entry"]
    fields = {
        "max_dpd_12m": ("Late payments in the past year", "The bank statement shows a matching payment made on time."),
        "enquiries_6m": ("Recent credit checks", "Two credit checks have the same date and lender reference."),
    }
    label, evidence = fields.get(entry["field"], (entry["field"].replace("_", " ").capitalize(), entry["source"]))
    recorded, correction = entry["reported"], entry["correction"]
    if entry["field"] == "max_dpd_12m":
        recorded, correction = ("Paid on time" if days == 0 else f"{days:g} days late"
                                for days in (recorded, correction))
    ink = colors.HexColor("#14282a")
    green = colors.HexColor("#21664f")
    muted = colors.HexColor("#53676a")
    styles = {
        "brand": ParagraphStyle("Brand", fontName="Helvetica-Bold", fontSize=11, leading=15, textColor=green),
        "title": ParagraphStyle("Title", fontName="Times-Bold", fontSize=33, leading=37, textColor=ink),
        "section": ParagraphStyle("Section", fontName="Helvetica-Bold", fontSize=13, leading=17, textColor=ink),
        "body": ParagraphStyle("Body", fontSize=11, leading=16, textColor=ink),
        "meta": ParagraphStyle("Meta", fontSize=9, leading=14, textColor=muted),
    }

    def line(value, style="body"):
        return Paragraph(escape(str(value)), styles[style])

    out = BytesIO()
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=48, rightMargin=48, topMargin=52, bottomMargin=48,
                            title="Spashta correction letter", author="Spashta")
    comparison = Table([
        [line("Credit record", "meta"), line("What the evidence suggests", "meta")],
        [line(recorded, "section"), line(correction, "section")],
    ], colWidths=[doc.width / 2 - 6] * 2)
    comparison.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#e8f1e9")),
        ("LINEBEFORE", (1, 0), (1, -1), 1, colors.white),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (-1, 0), 10),
        ("BOTTOMPADDING", (0, -1), (-1, -1), 11),
    ]))
    result = ("The automated check passed with the suggested correction." if entry["below_cutoff"] else
              "The automated check still flagged the application for review with the suggested correction.")
    doc.build([
        line("SPASHTA  /  DRAFT FOR BANK REVIEW", "brand"), Spacer(1, 13),
        line("Credit record correction", "title"), Spacer(1, 10),
        line(f"Application {draft['ref']}  ·  Revision {draft['revision']}", "meta"), Spacer(1, 25),
        line(label, "section"), Spacer(1, 8), comparison, Spacer(1, 13),
        line(evidence), line(f"Evidence reference {entry['evidence_ref']}", "meta"), Spacer(1, 22),
        line("What the recheck found", "section"), Spacer(1, 5), line(result),
        line("The bank makes the final decision."), Spacer(1, 22),
        line("Next step", "section"), Spacer(1, 5),
        line("Use the dispute conversation in your application to ask the bank to review the record."),
        Spacer(1, 27),
        line("Demo case · This draft is for in-app review.", "meta"),
        line(f"Recorded model ID {draft['model']}", "meta"),
    ])
    return out.getvalue()


def offers_for(inputs, purpose, gold_value=0, willing_to_pledge=False, audit=False):
    from api.loan.offers import flip_test, recommend
    occupation = ("salaried", "gig", "home_based", "shop_based", "gig")[int(inputs["occupation"])]
    profile = dict(applicant_id="synthetic", synthetic_applicant=True, age=int(inputs["age"]),
                   amount=int(inputs["loan_amount"]), monthly_income=int(inputs["monthly_income"]),
                   months=int(inputs["loan_tenure_months"]), gold_value=gold_value,
                   business_months=int(inputs["work_tenure_months"]), occupation=occupation,
                   purpose="business" if purpose == "business" else "personal",
                   willing_to_pledge=willing_to_pledge)
    result = recommend(profile)
    if audit:
        result["flip_test"] = flip_test(profile)
    return result
