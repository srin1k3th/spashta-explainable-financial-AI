import json
import numpy as np
from fastapi.testclient import TestClient
from api.credit import ROOT
from api.main import create_app
from data.credit import FIELDS, generate


def test_reference_scores_and_explanation(tmp_path):
    """Compare the deployed model with native sklearn predictions saved at export."""
    ref=json.loads((ROOT/"eval/stack.json").read_text())
    rows=generate()[0]
    with TestClient(create_app(tmp_path/"stack.db")) as client:
        for i,p in zip(ref["check_indices"],ref["native_probabilities"],strict=True):
            body={key:float(value) for key,value in zip(FIELDS,rows[i]) if key!="foir_after_loan"}
            response=client.post("/api/credit/score",json=body)
            assert response.status_code==200,response.text
            result=response.json()
            assert result["model"]=="Credit stack" and result["version"]==ref["sha256"]
            assert abs(result["probability"]-p)<1e-5
            assert abs(sum(result["groups"].values())-result["reference_difference"])<1e-6


def test_explainer_only_needs_batch_scores(monkeypatch):
    from api import credit
    _,cutoff,ref,weights,row,_=credit.model()
    calls=[]
    def predict(rows):
        calls.append(len(rows))
        return .1+.1*(np.asarray(rows)[:,1]>30)
    monkeypatch.setattr(credit,"model",lambda:(predict,cutoff,ref,weights,row,"test"))
    result=credit.compute(row)
    assert calls==[640,1,280]
    assert result["rows"]==sum(calls)
    assert abs(result["reference_difference"]-sum(result["groups"].values()))<1e-8
