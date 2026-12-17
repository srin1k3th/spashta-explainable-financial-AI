from fastapi.testclient import TestClient
from api.main import create_app


def test_all_journeys(tmp_path):
    client = TestClient(create_app(tmp_path/"records.db"))
    cases = client.get("/api/cases").json()
    assert len(cases) == 4
    for case in cases:
        path = "/api/cases/" + case["id"]
        out = client.get(path).json()
        if case["locked"]:
            assert out["locked"] and "reasons" not in out
            assert client.post(path+"/authenticate", json={"code":"invalid"}).status_code == 403
            client.post(path+"/authenticate", json={"code":"246810"})
            out = client.get(path).json()
        assert len(out["reasons"]) <= 3
        assert all("exact" not in f for f in out["inputs"])
        assert client.post(path+"/grievance").status_code == 200
        if out["errors"]:
            res = client.post(path+"/correct")
            if case["locked"]:
                assert res.status_code == 403
                client.post(path+"/step-up", json={"code":"135790"})
                res = client.post(path+"/correct")
            assert res.status_code == 200
        if out["offers"]:
            assert client.post(path+"/apply").status_code == 200
    assert client.get("/api/audit").status_code == 403
    client.post("/api/staff",json={"code":"864200"})
    assert client.get("/api/audit").json()["intact"]


def test_group_efficiency():
    from api.service import analyse
    for key in ("meena","selvi","irfan","aravind"):
        result = analyse(key)
        assert abs(sum(result["groups"].values())-result["difference"]) < 1e-7
        assert result["reconciliation"] < 1e-7
        assert result["rows"] > 0


def test_changed_payload_breaks_chain(tmp_path):
    from engine.record.store import connect, append, audit
    with connect(tmp_path/"audit.db") as db:
        append(db,"session","subject","correction",{"changed":True})
        assert audit(db)["intact"]
        db.execute("UPDATE event SET payload = '{}'")
        assert not audit(db)["intact"]
