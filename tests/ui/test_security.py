"""Security and online-application checks for the app server (docs/APP-SECURITY.md)."""
import time

import pytest
from fastapi.testclient import TestClient

from app import security as S
from app import store
from app.apply import quote

C = {"X-Spashta-App": "customer"}
B = {"X-Spashta-App": "bank"}


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("SPASHTA_APP_DB", str(tmp_path / "app.sqlite"))
    store.reset_for_tests()
    from app.server import app
    with TestClient(app) as c:
        yield c
    store.reset_for_tests()


def demo(c):
    return c.get("/api/auth/demo").json()


def sign_in(c, app, user, password=S.DEMO_PASSWORD):
    h = C if app == "customer" else B
    r = c.post("/api/auth/login", json=dict(app=app, user_id=user, password=password), headers=h)
    assert r.status_code == 200, r.text
    ch = r.json()
    assert ch["sent_to"].startswith("+91 •")
    r = c.post("/api/auth/code", json=dict(app=app, challenge_id=ch["challenge_id"], code=ch["demo_code"]), headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def test_everything_needs_sign_in(client):
    aid = demo(client)["customers"][0]["user_id"]
    assert client.get(f"/api/customers/{aid}/home", headers=C).status_code == 401
    assert client.get("/api/overview", headers=B).status_code == 401
    assert client.post("/api/loans/explain", json=dict(applicant_id=aid), headers=C).status_code == 401


def test_post_without_app_header_is_refused(client):
    r = client.post("/api/auth/login", json=dict(app="customer", user_id="X", password="y"))
    assert r.status_code == 403


def test_customer_sees_only_own_record(client):
    d = demo(client)
    me, other = d["customers"][0]["user_id"], d["customers"][1]["user_id"]
    who = sign_in(client, "customer", me)
    assert who["role"] == "applicant"
    assert client.get(f"/api/customers/{me}/home", headers=C).status_code == 200
    assert client.get(f"/api/customers/{other}/home", headers=C).status_code == 403
    assert client.post("/api/loans/explain", json=dict(applicant_id=other), headers=C).status_code == 403
    # role spoofing is ignored: still the applicant view, no score or threshold
    v = client.post("/api/loans/explain", json=dict(applicant_id=me, role="auditor"), headers=C).json()
    assert "score_logodds" not in v.get("decision", v) and "threshold_logodds" not in str(v)
    # staff-only endpoints refuse the customer even if they claim the bank app
    assert client.get("/api/overview", headers=B).status_code == 401


def test_staff_roles_come_from_the_session(client):
    sign_in(client, "bank", "OFF-101")
    assert client.get("/api/overview", headers=B).status_code == 200
    assert client.get("/api/security/overview", headers=B).status_code == 403  # auditor only
    assert client.post("/api/record/tamper-demo", headers=B).status_code == 403
    client.post("/api/auth/logout", headers=B)
    sign_in(client, "bank", "AUD-301")
    s = client.get("/api/security/overview", headers=B).json()
    assert s["model_integrity"]["ok"] is True
    assert any(e["action"] == "sign_in" for e in s["access_log"])


def test_wrong_password_and_lockout(client):
    for _ in range(S.LOCK_AFTER):
        r = client.post("/api/auth/login", json=dict(app="bank", user_id="ANL-201", password="nope"), headers=B)
        assert r.status_code == 401
    r = client.post("/api/auth/login", json=dict(app="bank", user_id="ANL-201", password=S.DEMO_PASSWORD), headers=B)
    assert r.status_code == 423
    r = client.post("/api/auth/login", json=dict(app="bank", user_id="NOPE-1", password="x"), headers=B)
    assert r.json()["detail"] == "ID or password is not right"  # same message for unknown IDs


def test_code_tries_and_reuse(client):
    r = client.post("/api/auth/login", json=dict(app="bank", user_id="OFF-101", password=S.DEMO_PASSWORD), headers=B)
    ch = r.json()
    bad = "000000" if ch["demo_code"] != "000000" else "111111"
    for _ in range(S.OTP_TRIES):
        assert client.post("/api/auth/code", json=dict(app="bank", challenge_id=ch["challenge_id"], code=bad),
                           headers=B).status_code == 401
    assert client.post("/api/auth/code", json=dict(app="bank", challenge_id=ch["challenge_id"], code=ch["demo_code"]),
                       headers=B).status_code == 429


def test_idle_sign_out(client, monkeypatch):
    sign_in(client, "bank", "OFF-101")
    assert client.get("/api/auth/me", headers=B).status_code == 200
    real = time.time
    monkeypatch.setattr(S.time, "time", lambda: real() + S.IDLE["bank"] + 5)
    r = client.get("/api/auth/me", headers=B)
    assert r.status_code == 401 and "no activity" in r.json()["detail"]


def test_security_headers(client):
    r = client.get("/api/status")
    assert "frame-ancestors 'self'" in r.headers["content-security-policy"]
    assert r.headers["x-content-type-options"] == "nosniff"
    assert r.headers["cache-control"] == "no-store"


def test_quote_apr_includes_fee():
    q = quote(100000, 12)
    assert q["emi_inr"] == 9073  # 16% reducing balance
    assert q["apr_pct"] > q["rate_pct"]  # the fee raises the all-in rate
    assert q["total_repayable_inr"] == q["emi_inr"] * 12 + q["fee_inr"] or abs(
        q["total_repayable_inr"] - (q["emi_inr"] * 12 + q["fee_inr"])) <= 12


def test_online_application_end_to_end(client):
    d = demo(client)
    me = d["customers"][-1]["user_id"]  # an approved applicant
    sign_in(client, "customer", me)
    pre = client.get("/api/apply/prefill", headers=C).json()
    assert set(pre["locked"]) <= {"age", "occupation", "city_tier"}
    f = pre["fields"]
    # required consents must be ticked
    r = client.post("/api/apply/sign", json=dict(fields=f, consents=dict(bureau=True)), headers=C)
    assert r.status_code == 422
    ch = client.post("/api/apply/sign", json=dict(fields=f, consents=dict(bureau=True, statement=True,
                                                                           processing=True)), headers=C).json()
    a = client.post("/api/apply/submit", json=dict(challenge_id=ch["challenge_id"], code=ch["demo_code"]),
                    headers=C).json()
    assert a["ref"].startswith("SPA-") and a["outcome"] in ("approved", "denied")
    assert a["consents"]["bureau"]["version"] == "v1"
    # the code cannot be replayed
    assert client.post("/api/apply/submit", json=dict(challenge_id=ch["challenge_id"], code=ch["demo_code"]),
                       headers=C).status_code == 410
    if a["outcome"] == "approved":
        assert a["kfs"]["apr_pct"] >= a["kfs"]["rate_pct"]
        c2 = client.post(f"/api/apply/{a['ref']}/accept-code", headers=C).json()
        acc = client.post(f"/api/apply/{a['ref']}/accept", json=dict(challenge_id=c2["challenge_id"],
                                                                    code=c2["demo_code"]), headers=C).json()
        assert acc["status"] == "accepted" and acc["accepted"]["cooling_off_ends"]
    # the bank sees it in the online applications list
    sign_in(client, "bank", "OFF-101")
    refs = [x["ref"] for x in client.get("/api/applications", headers=B).json()]
    assert a["ref"] in refs
