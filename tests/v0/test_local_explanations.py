from fastapi.testclient import TestClient
from api.main import create_app
from api.credit import EXCLUDED, FIELDS


def test_local_explanations_after_edit(tmp_path):
    with TestClient(create_app(tmp_path/"explanations.db")) as client:
        row=client.get("/api/credit").json()["example"]
        def score():
            response=client.post("/api/credit/score",json=row)
            assert response.status_code==200,response.text
            return response.json()
        a=score()
        repeat=score()
        row["max_dpd_12m"]=95
        b=score()
        assert not a["denied"] and b["denied"] and a["version"]==b["version"]
        assert a["receipt"]!=b["receipt"]
        for key in ("shap","lime"):
            assert a[key]["terms"]==repeat[key]["terms"]
            assert a[key]["terms"]!=b[key]["terms"]
        for result in (a,b):
            s=result["shap"]
            assert len(s["terms"])==18
            assert abs(s["baseline"]+sum(v["pp"]/100 for v in s["terms"])-result["probability"])<.0001
            assert {v["field"] for v in s["terms"] if v["sensitive"]}=={FIELDS[i] for i in EXCLUDED}
            assert result["lime"]["rows"]==2000
            assert result["lime"]["r2"]<=1
            assert abs(result["lime"]["error_pp"]-100*(result["lime"]["approximation"]-result["probability"]))<1e-6
