"""Run H3 once using frozen synthetic inputs and calibration-only cutoffs."""
import json
from pathlib import Path
import numpy as np
from scipy.special import logit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.neural_network import MLPClassifier
from sklearn.metrics import roc_auc_score
from lightgbm import LGBMClassifier
from skl2onnx import to_onnx
from data.credit import generate, persona


def run():
    root=Path(__file__).resolve().parents[1]
    x,y,labels=generate()
    test=slice(40000,50000)
    summary={"seed":17,"test_n":10000,"default_rate":float(y[test].mean())}
    for name,model in [("M1",make_pipeline(StandardScaler(),MLPClassifier(hidden_layer_sizes=(24,),early_stopping=True,max_iter=100,random_state=17))),("M2",LGBMClassifier(n_estimators=90,n_jobs=1,verbosity=-1,random_state=17))]:
        model.fit(x[:40000],y[:40000])
        cutoff=np.quantile(model.predict_proba(x[50000:55000])[:,1],.55)
        p=model.predict_proba(x[test])[:,1]
        summary[name]={"threshold":float(cutoff),"approval":float((p<cutoff).mean()),"auc":float(roc_auc_score(y[test],p))}
        if name=="M2":
            model.booster_.save_model(str(root/"fixtures/m2.txt"))
            continue
        (root/"fixtures/m1.onnx").write_bytes(to_onnx(model,x[:1],target_opset=17,options={id(model[-1]):{"zipmap":False}}).SerializeToString())
        rows=[persona(k) for k in ("meena","arjun","farida")]
        corrected=rows[0].copy()
        corrected[1]=0
        margins=logit(model.predict_proba([*rows,corrected])[:,1])-logit(cutoff)
        summary["margins"]=dict(zip(["meena","arjun","farida","meena_corrected"],map(float,margins)))
        summary["meena_corrected_m3"]=float(margins[-1]+.9)
        summary["hero_margins_pass"]=bool(margins[0]>=.3 and margins[-1]<=-.3 and margins[-1]+.9>=.3)
    (root/"eval/h3.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))


if __name__=="__main__":
    run()
