"""The deploy build: no WebSocket route, a home page, the public demo password, and a working seed."""
import shutil

from fastapi.testclient import TestClient

from api.lan import SEED, create_app
from test_lan import ORIGIN, login

CODE = "246810"


def test_no_websocket_route_and_home_page(tmp_path):
    app = create_app(tmp_path / "deploy.sqlite", {"shared_demo": CODE, "public_demo": True})
    assert not [route for route in app.routes if getattr(route, "path", "").startswith("/ws")]
    assert not [route for route in app.routes if type(route).__name__ == "WebSocketRoute"]
    with TestClient(app, headers=ORIGIN) as client:
        assert "Customer app" in client.get("/").text
        assert client.get("/lan/demo").json()["password"] == CODE
        assert "ws:" not in client.get("/").headers["content-security-policy"]


def test_private_build_hides_the_password(tmp_path):
    app = create_app(tmp_path / "private.sqlite", {"shared_demo": CODE})
    with TestClient(app, headers=ORIGIN) as client:
        assert client.get("/lan/demo").json() == {"public": False, "password": None,
                                                   "accounts": {"applicant": "customer", "banker": "banker",
                                                                "monitor": "monitor"}}


def test_seed_starts_with_a_model_and_sample_cases(tmp_path):
    path = tmp_path / "seeded.sqlite"
    shutil.copyfile(SEED, path)
    app = create_app(path, {"shared_demo": CODE, "public_demo": True})
    with TestClient(app, headers=ORIGIN) as banker:
        login(banker, "banker", CODE)
        state = banker.get("/lan/banker/state").json()
        assert state["model_ready"]
        assert {case["status"] for case in state["cases"]} == {"scored"}
        assert sorted(str(case["decision"]) for case in state["cases"]) == ["None", "approved", "rejected"]
        assert any((case["dispute"] or {}).get("outcome") == "open" for case in state["cases"])
        assert {p["status"] for p in state["payments"]} == {"confirmed", "held", "allowed"}
        assert state["consults"]
        assert banker.get("/lan/banker/records").json()["chain"]["intact"]
