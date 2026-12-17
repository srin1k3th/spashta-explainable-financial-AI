"""Three-screen live demo: WebSocket hub auth, scoping, replay; training job; explanation metrics."""
import time

import pytest
from starlette.websockets import WebSocketDisconnect

from app import store
from app.live import job
from tests.ui.test_security import B, C, client, demo, sign_in  # noqa: F401  (fixture)


def _until(ws, pred, n=50):
    for _ in range(n):
        m = ws.receive_json()
        if pred(m):
            return m
    raise AssertionError("message not received")


def test_ws_needs_sign_in(client):  # noqa: F811
    with pytest.raises(WebSocketDisconnect) as e:
        with client.websocket_connect("/ws?app=bank") as ws:
            ws.receive_json()
    assert e.value.code == 4401


def test_ws_refuses_other_origin(client):  # noqa: F811
    sign_in(client, "bank", "OFF-101")
    with pytest.raises(WebSocketDisconnect) as e:
        with client.websocket_connect("/ws?app=bank", headers={"origin": "http://evil.example"}) as ws:
            ws.receive_json()
    assert e.value.code == 4403


def test_scoping_and_replay(client):  # noqa: F811
    me, other = [c["user_id"] for c in demo(client)["customers"][:2]]
    sign_in(client, "customer", me)
    start = store.last_seq()
    store.emit("decision", dict(applicant_id=other, outcome="denied"))   # not mine
    store.emit("decision", dict(applicant_id=me, outcome="approved"))     # mine
    store.emit("explain_metric", dict(flow="loan", ms=1, rows=1))         # staff only
    # reconnect after a drop: replay from where the client left off, scoped to this customer
    with client.websocket_connect(f"/ws?app=customer&since={start}") as ws:
        hello = ws.receive_json()
        assert hello["type"] == "hello" and hello["me"]["user_id"] == me and hello["snapshot"] == {}
        ev = ws.receive_json()
        assert ev["type"] == "event" and ev["body"]["applicant_id"] == me
        ws.send_text("ping")
        assert _until(ws, lambda m: m["type"] in ("pong", "event"))["type"] == "pong"  # nothing else leaked
    sign_in(client, "bank", "MON-401")
    with client.websocket_connect(f"/ws?app=bank&since={start}") as ws:
        hello = ws.receive_json()
        assert hello["me"]["role"] == "monitor" and "metrics" in hello["snapshot"]
        kinds = [ws.receive_json()["kind"] for _ in range(3)]
        assert kinds == ["decision", "decision", "explain_metric"]
        store.emit("ticket_created", dict(ticket_id="T-x", applicant_id=other))  # live, after the replay
        assert _until(ws, lambda m: m.get("type") == "event")["kind"] == "ticket_created"


def test_monitor_is_read_only(client):  # noqa: F811
    sign_in(client, "bank", "MON-401")
    assert client.get("/api/applicants", headers=B).status_code == 403
    assert client.post("/api/live/train", json={}, headers=B).status_code == 403
    assert client.get("/api/live/state", headers=B).status_code == 200


def test_training_runs_out_of_process_with_real_progress(client):  # noqa: F811
    sign_in(client, "bank", "OFF-101")
    assert client.post("/api/live/train", json={"epochs": 5}, headers=B).status_code == 403  # officers can't
    sign_in(client, "bank", "ANL-201")
    st = client.post("/api/live/train", json={"epochs": 5}, headers=B).json()
    assert st["phase"] == "starting" and job.proc.pid != __import__("os").getpid()
    assert client.post("/api/live/train", json={"epochs": 5}, headers=B).status_code == 409  # one at a time
    for _ in range(240):
        if job.state["phase"] in ("done", "failed"):
            break
        time.sleep(0.5)
    s = job.state
    assert s["phase"] == "done", s.get("error")
    assert [h["epoch"] for h in s["history"]] == [1, 2, 3, 4, 5]
    assert 0.6 < s["history"][-1]["val_auc"] < 1 and s["deployed"] is False
    assert abs(s["live_m1"]["auc"] - 0.7727) < 0.01  # the live model's held-out AUC, measured in the worker
    done = [e for e in store.events_of(("training",)) if e["body"]["phase"] == "done"]
    assert done and done[-1]["body"]["candidate"]["auc"] > 0.6


def test_explanations_record_metrics(client):  # noqa: F811
    me = demo(client)["customers"][0]["user_id"]
    sign_in(client, "bank", "OFF-101")
    client.get(f"/api/risk/{me}", headers=B)
    st = client.get("/api/live/state", headers=B).json()
    m = st["metrics"]["default_risk"]
    assert m["n"] >= 1 and m["rows_p50"] > 1000 and m["ms_p50"] > 0


def test_pc_routes(client):  # noqa: F811
    for path, to in (("/applicant", "/#/c"), ("/banker", "/#/b"), ("/monitor", "/#/monitor")):
        r = client.get(path, follow_redirects=False)
        assert r.status_code in (302, 307) and r.headers["location"] == to
