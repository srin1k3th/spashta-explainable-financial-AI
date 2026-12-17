from fastapi.testclient import TestClient
from api.main import create_app


def test_model_workspace(tmp_path):
    client=TestClient(create_app(tmp_path/"record.db"))
    form=client.get("/api/credit").json()
    row=form["example"]
    a=client.post("/api/credit/score",json=row).json()
    assert a["model"]=="Credit stack" and a["rows"]>=640
    row["monthly_income"]=row["monthly_income"]*2
    b=client.post("/api/credit/score",json=row).json()
    assert b["burden"] < a["burden"]
    assert b["receipt"]!=a["receipt"]
    assert client.post("/api/credit/score",json={**row,"monthly_income":0}).status_code==422
