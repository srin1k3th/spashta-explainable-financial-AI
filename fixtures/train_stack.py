"""Train the default credit ensemble, validate the exported ONNX, then publish it."""
import hashlib
import json
from pathlib import Path
from time import perf_counter
import numpy as np
from lightgbm import LGBMClassifier
from xgboost import XGBClassifier
from sklearn.ensemble import StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedKFold
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from skl2onnx import to_onnx, update_registered_converter
from skl2onnx.common.shape_calculator import calculate_linear_classifier_output_shapes
from onnxmltools.convert.xgboost.operator_converters.XGBoost import convert_xgboost
from onnxmltools.convert.lightgbm.operator_converters.LightGbm import convert_lightgbm
from data.credit import generate
from fixtures.onnx_model import session
from threadpoolctl import threadpool_limits

ROOT=Path(__file__).resolve().parents[1]


def fit_stack(progress=lambda stage, **metrics: None):
    progress("Generating synthetic credit records")
    x,y,_=generate()
    train_x,train_y=x[:40000],y[:40000]
    test=x[40000:50000]
    calibration=x[50000:55000]
    models=[("xgb",XGBClassifier(n_estimators=90,max_depth=3,n_jobs=1,random_state=17)),
            ("lgbm",LGBMClassifier(n_estimators=90,num_leaves=15,n_jobs=1,verbosity=-1,random_state=17)),
            ("mlp",make_pipeline(StandardScaler(),MLPClassifier(hidden_layer_sizes=(24,),early_stopping=True,random_state=17)))]
    stack=StackingClassifier(models,final_estimator=LogisticRegression(),stack_method="predict_proba",
                             cv=StratifiedKFold(5,shuffle=True,random_state=17),n_jobs=1)
    progress("Fitting XGBoost, LightGBM and MLP with five-fold stacking", train_n=len(train_y), folds=5)
    stack.fit(train_x,train_y)
    progress("Exporting the fitted stack to ONNX")
    for klass,alias,convert in ((XGBClassifier,"StackXGB",convert_xgboost),(LGBMClassifier,"StackLGBM",convert_lightgbm)):
        update_registered_converter(klass,alias,calculate_linear_classifier_output_shapes,convert,
                                    options={"zipmap":[True,False,"columns"],"nocl":[True,False]})
    blob=to_onnx(stack,x[:1],target_opset={"":17,"ai.onnx.ml":3}, options={id(stack):{"zipmap":False}}).SerializeToString()
    progress("Checking ONNX agreement on the held-out split", test_n=len(test))
    predict=session(blob)
    native=stack.predict_proba(test)[:,1]
    error=float(np.max(np.abs(native-predict(test))))
    if error>1e-5:
        raise RuntimeError(f"ONNX probability mismatch {error}")
    indices=np.linspace(0,9999,100,dtype=int)
    report=dict(seed=17,train_n=len(train_y),test_n=len(test),calibration_n=len(calibration),
                folds=5,sha256=hashlib.sha256(blob).hexdigest(),export_max_error=error,
                check_indices=(indices+40000).tolist(),native_probabilities=native[indices].tolist(),models={})
    progress("Calibrating the decision cutoff and measuring held-out performance",
             calibration_n=len(calibration), export_max_error=error)
    report["models"]["stack"]=evaluate(predict, x, y)
    return blob, report, x, y


def evaluate(score, x, y):
    test=x[40000:50000]
    calibration=x[50000:55000]
    threshold=float(np.quantile(score(calibration),.55))
    probabilities=score(test)
    times=[]
    for _ in range(51):
        start=perf_counter()
        score(test[:100])
        times.append((perf_counter()-start)*1000)
    return dict(auc=float(roc_auc_score(y[40000:50000],probabilities)),threshold=threshold,
                approval=float(np.mean(probabilities<threshold)),batch_100_ms_p50=float(np.median(times[1:])))


def train():
    blob, report, x, y = fit_stack()
    baseline=make_pipeline(StandardScaler(),LogisticRegression()).fit(x[:40000],y[:40000])
    report["models"]["logistic"]=evaluate(lambda rows:baseline.predict_proba(rows)[:,1], x, y)
    m1=ROOT/"fixtures/m1.onnx"
    if m1.exists():
        report["models"]["mlp"]=evaluate(session(m1.read_bytes()), x, y)
    (ROOT/"fixtures/credit-stack.onnx").write_bytes(blob)
    (ROOT/"eval/stack.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(report["models"],indent=2),report["export_max_error"])


if __name__=="__main__":
    with threadpool_limits(limits=1):
        train()
