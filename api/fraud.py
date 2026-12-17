"""Explainable synthetic payment review with a customer-to-bank handoff."""
import json
import secrets
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from api.loan.workflow import iso
from engine.record.store import append

PolicyCase = Literal["routine", "new_payee", "unusual_activity"]
POLICY = "payment-review-v1"
THRESHOLD = 50
EXAMPLES = {
    "routine": (1800, "City utilities", True, True, 1),
    "new_payee": (18500, "Metro electronics", False, True, 2),
    "unusual_activity": (28000, "Demo market", False, False, 5),
}
TYPICAL_AMOUNT = 2400


def evaluate(amount, known_payee, known_device, recent):
    signals = []
    if amount >= 4 * TYPICAL_AMOUNT:
        signals.append({"name": "Unusual payment amount", "detail": "At least 4× this profile’s typical payment.", "points": 30})
    if not known_payee:
        signals.append({"name": "First payment to this recipient", "detail": "Recipient is absent from the profile’s payment history.", "points": 25})
    if not known_device:
        signals.append({"name": "New device", "detail": "Device has no prior activity in this synthetic profile.", "points": 25})
    if recent >= 4:
        signals.append({"name": "Several recent attempts", "detail": "At least four attempts in ten minutes.", "points": 20})
    return signals


class Simulation(BaseModel):
    scenario: PolicyCase
    request_id: str = Field(min_length=1, max_length=80)


class Review(BaseModel):
    action: Literal["release", "block"]
    note: str = Field(min_length=1, max_length=1000)


class Fraud:
    def __init__(self, db, publish):
        self.db, self.publish = db, publish
        db.execute("CREATE TABLE IF NOT EXISTS demo_payment (id TEXT PRIMARY KEY, state TEXT NOT NULL)")
        self.items = {key: json.loads(raw) for key, raw in db.execute("SELECT id,state FROM demo_payment ORDER BY rowid")}

    def save(self, item, step, actor=None, note=""):
        updated = {**item, "timeline": [*item["timeline"], {"at": iso(), "step": step}]}
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO demo_payment VALUES (?, ?)", (item["id"], json.dumps(updated)))
            append(self.db, actor or item["owner"], item["id"], "payment_" + step, {
                "policy": POLICY, "status": item["status"], "amount": item["amount"], "at": updated["timeline"][-1]["at"],
                "note": note, "signals": updated["signals"],
            })
        self.items[item["id"]] = updated
        self.publish(owner=item["owner"])
        return updated

    def get(self, payment, owner=None):
        item = self.items.get(payment)
        if item is None or (owner is not None and owner != item["owner"]):
            raise HTTPException(404, "Payment not found.")
        return item

    def transfer_owner(self, previous, owner):
        for item in list(self.items.values()):
            if item["owner"] == previous:
                self.save({**item, "owner": owner}, "linked_to_customer")

    def view(self, item, role):
        if role == "monitor":
            return {key: item[key] for key in ("id", "status", "score", "timeline")}
        fields = ("id", "amount", "recipient", "status", "timeline", "note")
        if role == "banker":
            fields += ("score", "signals", "facts")
        result = {key: item[key] for key in fields}
        if role == "banker":
            result.update(policy=POLICY, threshold=THRESHOLD)
        return result

    def snapshot(self, role, owner):
        return [self.view(item, role) for item in reversed(list(self.items.values()))
                if role != "applicant" or owner == item["owner"]]


def routes(require):
    api = APIRouter()

    @api.post("/lan/applicant/payments", status_code=201)
    async def simulate(body: Simulation, request: Request):
        demo, owner = require(request, "applicant")
        previous = next((item for item in demo.fraud.items.values()
                         if item["owner"] == owner and item["request_id"] == body.request_id), None)
        if previous:
            return demo.fraud.view(previous, "applicant")
        if sum(item["owner"] == owner and item["status"] in ("held", "confirmed")
               for item in demo.fraud.items.values()) >= 10:
            raise HTTPException(429, "Resolve open payments before adding another.")
        amount, recipient, known_payee, known_device, recent = EXAMPLES[body.scenario]
        signals = evaluate(amount, known_payee, known_device, recent)
        score = sum(rule["points"] for rule in signals)
        status = "held" if score >= THRESHOLD else "allowed"
        item = demo.fraud.save(dict(id=secrets.token_hex(7), owner=owner, request_id=body.request_id,
                                    amount=amount, recipient=recipient, status=status, score=score, signals=signals,
                                    facts=dict(typical_amount=TYPICAL_AMOUNT, known_payee=known_payee,
                                               known_device=known_device, attempts_last_10m=recent),
                                    timeline=[], note=""), status)
        return demo.fraud.view(item, "applicant")

    @api.post("/lan/applicant/payments/{payment}/code")
    async def confirm_code(payment: str, request: Request):
        demo, owner = require(request, "applicant")
        item = demo.fraud.get(payment, owner)
        if item["status"] != "held":
            raise HTTPException(409, "This payment is no longer awaiting confirmation.")
        return demo.challenges.start(owner, "payment", payment, None)

    @api.post("/lan/applicant/payments/{payment}/confirm")
    async def confirm(payment: str, body: LoginLikeCode, request: Request):
        demo, owner = require(request, "applicant")
        item = demo.fraud.get(payment, owner)
        if item["status"] != "held":
            raise HTTPException(409, "This payment is no longer awaiting confirmation.")
        demo.challenges.verify(owner, "payment", payment, body)
        updated = demo.fraud.save({**item, "status": "confirmed"}, "confirmed")
        demo.challenges.finish(body)
        return demo.fraud.view(updated, "applicant")

    @api.post("/lan/applicant/payments/{payment}/report")
    async def report(payment: str, request: Request):
        demo, owner = require(request, "applicant")
        item = demo.fraud.get(payment, owner)
        if item["status"] not in ("held", "confirmed"):
            raise HTTPException(409, "This payment is no longer under review.")
        updated = demo.fraud.save({**item, "status": "reported"}, "reported")
        return demo.fraud.view(updated, "applicant")

    @api.post("/lan/banker/payments/{payment}/review")
    async def review(payment: str, body: Review, request: Request):
        demo, actor = require(request, "banker")
        item = demo.fraud.get(payment)
        note = body.note.strip()
        if not note:
            raise HTTPException(422, "Enter a review note.")
        if body.action == "release" and item["status"] != "confirmed":
            raise HTTPException(409, "A payment can be released after customer confirmation.")
        if body.action == "block" and item["status"] not in ("held", "confirmed", "reported"):
            raise HTTPException(409, "This payment is no longer under review.")
        status = "released" if body.action == "release" else "blocked"
        updated = demo.fraud.save({**item, "status": status, "note": note}, status, actor, note)
        demo.security.event("banker", actor, "payment_" + status, payment)
        return demo.fraud.view(updated, "banker")

    return api


class LoginLikeCode(BaseModel):
    challenge_id: str = Field(pattern=r"^[0-9a-f]{32}$")
    code: str = Field(pattern=r"^\d{6}$")
