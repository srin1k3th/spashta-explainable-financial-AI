from fastapi.testclient import TestClient

from api.lan import create_app
from test_lan import CODES, ORIGIN, login, until


def test_sign_in_code_and_live_payment_review(tmp_path):
    codes = {**CODES, "second_customer": "second-customer-test-pass"}
    app = create_app(tmp_path / "payments.sqlite", codes)
    with TestClient(app, headers=ORIGIN) as banker:
        customers = [TestClient(app, headers=ORIGIN) for _ in range(2)]
        person, other = customers
        for client in customers:
            client.portal = banker.portal
        start = person.post("/lan/applicant/login", json={"account": "customer", "password": CODES["applicant"]}).json()
        code = {"challenge_id": start["challenge_id"], "code": start["demo_code"]}
        assert person.get("/lan/applicant/state").status_code == 401
        assert other.post("/lan/applicant/login/verify", json=code).status_code == 400
        assert person.post("/lan/applicant/login/resend", json={"challenge_id": code["challenge_id"]}).status_code == 429
        assert person.post("/lan/applicant/login/verify", json=code).status_code == 204
        assert person.post("/lan/applicant/login/verify", json=code).status_code == 400
        login(other, "applicant", codes["second_customer"], "customer2")
        assert banker.post("/lan/banker/login", json={"account": "banker", "password": "wrong"}).status_code == 401
        assert banker.get("/lan/banker/state").status_code == 401
        assert banker.post("/lan/banker/login/verify", json=code).status_code == 404
        login(banker, "banker", CODES["banker"])

        with banker.websocket_connect("/ws/banker") as ws:
            assert ws.receive_json()["payments"] == []
            allowed = person.post("/lan/applicant/payments", json={"scenario": "routine", "request_id": "a"}).json()
            assert allowed["status"] == "allowed"
            held = person.post("/lan/applicant/payments", json={"scenario": "unusual_activity", "request_id": "b"}).json()
            assert held["status"] == "held" and "signals" not in held
            found = until(ws, lambda s: any(p["id"] == held["id"] for p in s["payments"]))["payments"][0]
            assert found["score"] == sum(r["points"] for r in found["signals"])
            assert found["score"] >= found["threshold"]
            assert other.get("/lan/applicant/state").json()["payments"] == []
            url = f"/lan/applicant/payments/{held['id']}"
            review_url = f"/lan/banker/payments/{held['id']}/review"
            assert other.post(url + "/report").status_code == 404
            assert banker.post(review_url, json={"action": "release", "note": "Review"}).status_code == 409
            hold_code = person.post(url + "/code").json()
            assert person.post(url + "/confirm", json={"challenge_id": hold_code["challenge_id"],
                                                       "code": hold_code["demo_code"]}).json()["status"] == "confirmed"
            assert banker.post(review_url, json={"action": "release", "note": "Confirmed by customer."}).json()["status"] == "released"
            second = person.post("/lan/applicant/payments", json={"scenario": "new_payee", "request_id": "c"}).json()
            assert second["status"] == "held"
            assert person.post(f"/lan/applicant/payments/{second['id']}/report").json()["status"] == "reported"
            assert banker.post(f"/lan/banker/payments/{second['id']}/review",
                               json={"action": "block", "note": "Customer reported it."}).json()["status"] == "blocked"
        assert banker.get("/lan/banker/records").json()["chain"]["intact"]
        assert person.post("/lan/applicant/logout").status_code == 204
        login(person, "applicant", CODES["applicant"])
        assert [p["status"] for p in person.get("/lan/applicant/state").json()["payments"]] == ["blocked", "released", "allowed"]


def test_email_alias_keeps_customer_records_with_shared_demo_code(tmp_path):
    shared = "654321"
    codes = {**CODES, "shared_demo": shared,
             "applicant_email": "alex@example.test", "applicant_name": "Alex"}
    app = create_app(tmp_path / "demo-login.sqlite", codes)
    with TestClient(app, headers=ORIGIN) as client:
        for role in ("banker", "monitor"):
            login(client, role, shared)
            assert client.get(f"/lan/{role}/state").status_code == 200

        login(client, "applicant", shared)
        payment = client.post("/lan/applicant/payments", json={
            "scenario": "routine", "request_id": "existing-payment",
        }).json()
        assert client.post("/lan/applicant/logout").status_code == 204

        assert client.post("/lan/applicant/login", json={
            "account": "alex@example.test", "password": CODES["applicant"],
        }).status_code == 401
        start = client.post("/lan/applicant/login", json={
            "account": "  ALEX@example.test  ", "password": shared,
        })
        assert start.status_code == 200
        body = start.json()
        assert client.get("/lan/applicant/state").status_code == 401
        assert client.post("/lan/applicant/login/verify", json={
            "challenge_id": body["challenge_id"], "code": body["demo_code"],
        }).status_code == 204
        state = client.get("/lan/applicant/state").json()
        assert state["display_name"] == "Alex"
        assert [item["id"] for item in state["payments"]] == [payment["id"]]
        assert "display_name" not in client.get("/lan/monitor/state").json()
        assert client.post("/lan/banker/login", json={
            "account": "alex@example.test", "password": shared,
        }).status_code == 401
