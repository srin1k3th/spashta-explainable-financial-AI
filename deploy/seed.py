"""Build deploy/seed.sqlite: a trained model and sample cases, made through the app's own flows.

Run from the repository root:  python -m deploy.seed

On first start, `api.lan:configured_app` copies the seed to SPASHTA_DB when that file does not exist yet.
Everything in it is synthetic.
"""
import os
import time
from pathlib import Path

from fastapi.testclient import TestClient

from api.lan import DEFAULT_DEMO_CODE, SEED, create_app

ORIGIN = {"Origin": "http://testserver"}
CODE = os.environ.get("SPASHTA_SHARED_DEMO_CODE", DEFAULT_DEMO_CODE)


def login(client, role):
    account = "customer" if role == "applicant" else role
    begin = client.post(f"/lan/{role}/login", json={"account": account, "password": CODE})
    begin.raise_for_status()
    if begin.status_code == 200:
        ticket = begin.json()
        client.post(f"/lan/{role}/login/verify",
                    json={"challenge_id": ticket["challenge_id"], "code": ticket["demo_code"]}).raise_for_status()


def wait(check, what, timeout=600):
    end = time.time() + timeout
    while time.time() < end:
        result = check()
        if result:
            return result
        time.sleep(0.5)
    raise TimeoutError(f"Timed out waiting for {what}")


def ok(response):
    if response.status_code >= 400:
        raise RuntimeError(f"{response.request.method} {response.request.url.path}: {response.status_code} {response.text}")
    return response.json() if response.content else None


def apply(applicant, fixture, request_id, purpose, **changes):
    form = ok(applicant.get(f"/lan/applicant/form?fixture={fixture}"))
    inputs = {**form["example"], **changes}
    ticket = ok(applicant.post("/lan/applicant/sign", json={
        "inputs": inputs, "request_id": request_id, "fixture": fixture, "purpose": purpose,
        "consents": {"bureau": True, "statement": True, "processing": True}}))
    case = ok(applicant.post("/lan/applicant/applications", json={
        "challenge_id": ticket["challenge_id"], "code": ticket["demo_code"], "request_id": request_id}))

    def scored():
        found = next(c for c in ok(applicant.get("/lan/applicant/state"))["cases"] if c["id"] == case["id"])
        if found["status"] == "failed":
            raise RuntimeError(f"Scoring failed for {fixture}")
        return found if found["status"] == "scored" else None

    found = wait(scored, f"{fixture} to be scored")
    print(f"  {fixture}: {found['reference']} scored")
    return found


def build(path: Path):
    if path.exists():
        path.unlink()
    app = create_app(path, {"shared_demo": CODE})
    clients = {role: TestClient(app, headers=ORIGIN) for role in ("monitor", "applicant", "banker")}
    monitor, applicant, banker = clients["monitor"], clients["applicant"], clients["banker"]
    with monitor:
        for client in (applicant, banker):
            client.portal = monitor.portal
        for role, client in clients.items():
            login(client, role)

        print("Training the credit model")
        ok(monitor.post("/lan/monitor/train"))
        training = wait(lambda: (t := ok(monitor.get("/lan/monitor/state"))["training"])["state"] != "running" and t,
                        "training")
        if training["state"] != "ready":
            raise RuntimeError(f"Training failed: {training}")

        print("Loan applications")
        # 1. Meena: rejected; she disputes the overdue days on her bureau record and the bank replies.
        meena = apply(applicant, "meena", "seed-meena", "home_repair")
        ok(banker.post(f"/lan/banker/{meena['id']}/decision", json={
            "revision": 1, "decision": "rejected",
            "note": "Recent 61-90 day overdue entry on the bureau record."}))
        ok(applicant.post(f"/lan/applicant/{meena['id']}/dispute", json={
            "note": "That loan instalment was paid on time. My statement shows the debit on the due date."}))
        ok(banker.post(f"/lan/banker/{meena['id']}/dispute-message", json={
            "revision": 1, "note": "Thank you. We are checking the statement debit against the bureau entry."}))

        # 2. Arjun: approved by the bank, and he accepts the offer.
        arjun = apply(applicant, "arjun", "seed-arjun", "education")
        ok(banker.post(f"/lan/banker/{arjun['id']}/decision", json={
            "revision": 1, "decision": "approved", "note": "Steady income and no missed payments."}))
        code = ok(applicant.post(f"/lan/applicant/{arjun['id']}/accept-code"))
        ok(applicant.post(f"/lan/applicant/{arjun['id']}/accept", json={
            "challenge_id": code["challenge_id"], "code": code["demo_code"], "request_id": "seed-arjun-accept"}))

        # 3. Farida: scored and waiting in the banker's queue.
        apply(applicant, "farida", "seed-farida", "business")

        print("Payments")
        held = ok(applicant.post("/lan/applicant/payments", json={"scenario": "unusual_activity", "request_id": "seed-pay-1"}))
        code = ok(applicant.post(f"/lan/applicant/payments/{held['id']}/code"))
        ok(applicant.post(f"/lan/applicant/payments/{held['id']}/confirm", json={
            "challenge_id": code["challenge_id"], "code": code["demo_code"]}))
        ok(applicant.post("/lan/applicant/payments", json={"scenario": "new_payee", "request_id": "seed-pay-2"}))
        ok(applicant.post("/lan/applicant/payments", json={"scenario": "routine", "request_id": "seed-pay-3"}))

        print("Consultation")
        suggested = ok(applicant.get("/lan/applicant/programs"))["programs"]
        if suggested:
            ok(applicant.post("/lan/applicant/consults", json={
                "program_id": suggested[0]["id"], "note": "Can you explain how this works for me?"}))

        for role, client in clients.items():
            ok(client.post(f"/lan/{role}/logout"))
    print(f"Wrote {path}")


if __name__ == "__main__":
    SEED.parent.mkdir(parents=True, exist_ok=True)
    build(SEED)
