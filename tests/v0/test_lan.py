from contextlib import ExitStack

from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect
import pytest

from api.lan import create_app

CODES = {role: f"{role}-test-demo-secret" for role in ("applicant", "banker", "monitor")}
ORIGIN = {"Origin": "http://testserver"}


def until(socket, predicate):
    for _ in range(40):
        snapshot = socket.receive_json()
        if predicate(snapshot):
            return snapshot
    pytest.fail("Expected state did not arrive")


def test_three_role_lan(tmp_path):
    path = tmp_path / "lan.sqlite"
    app = create_app(path, {**CODES, "second_customer": "other-customer-demo-secret"})
    clients = {role: TestClient(app, headers=ORIGIN) for role in CODES}
    monitor, applicant, banker = (clients[r] for r in ("monitor", "applicant", "banker"))
    with monitor, ExitStack() as sockets:
        for role, client in clients.items():
            client.portal = monitor.portal
            login(client, role, CODES[role])
        assert applicant.post("/lan/monitor/train").status_code == 401
        assert monitor.post("/lan/monitor/train", headers={"Origin": "http://example.org"}).status_code == 403
        assert banker.post("/lan/applicant/applications", json={"challenge_id": "a" * 32, "code": "123456", "request_id": "reject-me"}).status_code == 401
        with pytest.raises(WebSocketDisconnect):
            with applicant.websocket_connect("/ws/banker"):
                pass
        with pytest.raises(WebSocketDisconnect):
            with banker.websocket_connect("/ws/banker", headers={"Origin": "http://example.org"}):
                pass
        live = {role: sockets.enter_context(monitor.websocket_connect(f"/ws/{role}",
                headers={"Cookie": f"spashta_{role}={client.cookies.get(f'spashta_{role}')}" }))
                for role, client in clients.items()}
        for ws in live.values():
            assert ws.receive_json()["type"] == "snapshot"

        assert not applicant.get("/lan/applicant/state").json()["model_ready"]
        assert monitor.post("/lan/monitor/train").status_code == 202
        assert monitor.post("/lan/monitor/train").status_code == 409
        ready = until(live["monitor"], lambda s: s["training"]["state"] in ("ready", "failed"))
        training = ready["training"]
        assert training["state"] == "ready", training
        assert training["report"]["train_n"] == 40000
        assert training["report"]["folds"] == 5
        assert training["report"]["export_max_error"] < 1e-5
        assert len(training["stages"]) >= 5

        form = applicant.get("/lan/applicant/form").json()
        body = form["example"]
        assert applicant.post("/lan/applicant/sign", json={
            "inputs": {**body, "age": body["age"] + 1}, "request_id": "blocked-source-edit",
            "consents": {"bureau": True, "statement": True, "processing": True},
        }).status_code == 422
        request = signed(applicant, body, "create-example")
        wrong = {**request, "code": "000000" if request["code"] != "000000" else "111111"}
        assert applicant.post("/lan/applicant/applications", json=wrong).status_code == 400
        response = applicant.post("/lan/applicant/applications", json=request)
        assert response.status_code == 202, response.text
        case_id = response.json()["id"]
        assert applicant.post("/lan/applicant/applications", json=request).json()["id"] == case_id
        applicant_state = until(live["applicant"], lambda s: s["cases"] and s["cases"][0]["status"] in ("scored", "failed"))
        assert applicant_state["cases"][0]["status"] == "scored", applicant_state
        officer = until(live["banker"], lambda s: s["cases"] and s["cases"][0]["status"] == "scored")["cases"][0]
        assert applicant_state["cases"][0]["id"] == case_id
        assert "shap" not in applicant_state["cases"][0]["result"]
        assert "probability" not in applicant_state["cases"][0]["result"]
        assert set(r["field"] for r in applicant_state["cases"][0]["result"]["reasons"]).isdisjoint(
            {"occupation", "age", "city_tier", "region_cluster"})
        first = officer["result"]
        metrics = until(live["monitor"], lambda s: s["cases"] and s["cases"][0]["status"] == "scored")["cases"][0]
        assert "inputs" not in metrics
        assert first["lime"]["rows"] == first["lime"]["perturbations"] == 2000
        shap = first["shap"]
        assert shap["background_rows"] == 20 and 0 < shap["coalitions"] <= 512
        assert shap["rows"] == (shap["coalitions"] + 1) * 20 + 1
        assert abs(shap["baseline"] + sum(t["pp"] for t in shap["terms"]) / 100 - first["probability"]) < 1e-5
        assert first["agreement"]["k"] == 5
        assert shap["elapsed_ms"] > 0 and first["lime"]["elapsed_ms"] > 0
        assert abs(first["lime"]["error_pp"] - (first["lime"]["approximation"] - first["probability"]) * 100) < 1e-8

        other = TestClient(app, headers=ORIGIN)
        other.portal = monitor.portal
        login(other, "applicant", "other-customer-demo-secret", "customer2")
        assert other.get("/lan/applicant/state").json()["cases"] == []
        assert other.post(f"/lan/applicant/{case_id}/dispute", json={"note": "Other session"}).status_code == 404

        assert banker.post(f"/lan/banker/{case_id}/decision", json={"decision": "rejected", "revision": 1}).status_code == 200
        live_decision = until(live["monitor"], lambda s: any(c["decision"] == "rejected" for c in s["cases"]))
        assert live_decision["cases"][0]["id"] == case_id
        assert applicant.post(f"/lan/applicant/{case_id}/dispute", json={"note": "Please review the overdue days"}).status_code == 200
        assert banker.post(f"/lan/banker/{case_id}/review", json={"outcome": "documents_requested", "note": "Add the statement reference", "revision": 1}).status_code == 200
        assert applicant.post(f"/lan/applicant/{case_id}/dispute", json={"note": "The statement reference is EMI-03."}).status_code == 200
        assert banker.post(f"/lan/banker/{case_id}/review", json={"outcome": "accepted", "note": "Recheck the corrected history", "revision": 1}).status_code == 200
        packet = applicant.get(f"/lan/applicant/{case_id}/packet.pdf")
        assert packet.status_code == 200 and packet.content.startswith(b"%PDF")
        test = applicant.post(f"/lan/applicant/{case_id}/check", json={"amount": 150000, "months": 36, "correction": "max_dpd_12m"})
        assert test.status_code == 200 and test.json()["same_model"]
        assert applicant.get("/lan/applicant/state").json()["cases"][0]["revision"] == 1
        body["max_dpd_12m"] = 0
        response = applicant.post(f"/lan/applicant/{case_id}/rescore", json=signed(applicant, body, "updated-example", case_id, 1))
        assert response.status_code == 202, response.text

        sockets.close()
        with applicant_cookie_socket(monitor, applicant) as ws:
            recovered = until(ws, lambda s: s["cases"][0]["status"] == "scored")["cases"][0]
            assert recovered["revision"] == 2
        second = banker.get("/lan/banker/state").json()["cases"][0]
        assert second["result"]["shap"]["terms"] != first["shap"]["terms"]
        assert second["history"][0]["decision"] == "rejected"
        assert second["history"][0]["dispute"]["outcome"] == "accepted"
        assert banker.post(f"/lan/banker/{case_id}/decision", json={"decision": "approved", "revision": 1}).status_code == 409
        assert banker.post(f"/lan/banker/{case_id}/decision", json={"decision": "approved", "revision": 2}).status_code == 200
        assert applicant.get("/lan/applicant/state").json()["cases"][0]["decision"] == "approved"
        accept = applicant.post(f"/lan/applicant/{case_id}/accept-code").json()
        accepted = applicant.post(f"/lan/applicant/{case_id}/accept", json=confirmation(accept, "accept"))
        assert accepted.json()["simulated"] and accepted.json()["cooling_off_ends"]
        assert banker.post(f"/lan/banker/{case_id}/replay?revision=1").json()["matches"]
        assert banker.get(f"/lan/banker/{case_id}/record").json()["chain"]["intact"]
        assert banker.get(f"/lan/banker/{case_id}/risk").json()["band"] in {"low", "watch", "high"}
        comparison = banker.get(f"/lan/banker/{case_id}/compare").json()
        assert comparison["stack"]["version"] == second["result"]["version"]
        assert comparison["stack"]["version"] != comparison["challenger"]["version"]
        book = banker.get("/lan/banker/risk-book").json()
        assert book["items"] and book["version"] == comparison["stack"]["version"]
        detail = banker.get(f"/lan/banker/risk-book/{book['items'][0]['id']}", params={"version": book["version"]}).json()
        assert detail["band"] == "watch"
        assert "log_odds" not in next(g for g in detail["groups"] if g["sensitive"])
        assert banker.get("/lan/auditor/overview").status_code == 401
        audit = monitor.post("/lan/auditor/tamper-demo").json()
        assert audit["real"]["intact"] and not audit["copy"]["intact"]

        suggested = applicant.get("/lan/applicant/programs").json()["programs"]
        assert suggested and "profile" not in suggested[0]
        consult = applicant.post("/lan/applicant/consults", json={"program_id": suggested[0]["id"], "case_id": case_id})
        assert consult.status_code == 201, consult.text
        consult_id = consult.json()["id"]
        assert banker.post(f"/lan/banker/consults/{consult_id}",
                           json={"outcome": "follow_up", "note": "Review disclosures"}).status_code == 200
        assert applicant.get("/lan/applicant/state").json()["consults"][0]["outcome"] == "follow_up"

    with TestClient(create_app(path, CODES), headers=ORIGIN, cookies=applicant.cookies) as restarted:
        state = restarted.get("/lan/applicant/state").json()
        assert state["model_ready"] and state["cases"][0]["decision"] == "approved"


def applicant_cookie_socket(server, applicant):
    return server.websocket_connect("/ws/applicant", headers={
        "Cookie": f"spashta_applicant={applicant.cookies.get('spashta_applicant')}"})


def confirmation(challenge, req_id):
    return {"challenge_id": challenge["challenge_id"], "code": challenge["demo_code"], "request_id": req_id}


def signed(client, inputs, req_id, case_id=None, revision=None):
    response = client.post("/lan/applicant/sign", json={
        "inputs": inputs, "request_id": req_id, "consents": {"bureau": True, "statement": True, "processing": True},
        "case_id": case_id, "revision": revision,
    })
    assert response.status_code == 200, response.text
    return confirmation(response.json(), req_id)


def login(client, role, code, account=None):
    identity = account or ("customer" if role == "applicant" else role)
    begin = client.post(f"/lan/{role}/login", json={"account": identity, "password": code})
    if role in ("banker", "monitor"):
        assert begin.status_code == 204, begin.text
        assert f"spashta_{role}" in client.cookies
        return
    assert begin.status_code == 200, begin.text
    result = begin.json()
    assert f"spashta_{role}" not in client.cookies
    end = client.post(f"/lan/{role}/login/verify", json={
        "challenge_id": result["challenge_id"], "code": result["demo_code"],
    })
    assert end.status_code == 204, end.text
    return result
