"""Model-agnostic explanations for the editable inputs in the credit workspace."""
from functools import lru_cache
from threading import Lock
from time import perf_counter

import numpy as np
import shap
from lime.lime_tabular import LimeTabularExplainer
from shap.utils._legacy import DenseData

from data.credit import FIELDS, generate, ratio

DERIVED=FIELDS.index("foir_after_loan")
EDITABLE=[i for i in range(len(FIELDS)) if i!=DERIVED]
NAMES=[FIELDS[i] for i in EDITABLE]
COUNT_FIELDS={0,1,2,4,5,7,8,10,12,14,16,17,18}
# KernelExplainer currently samples masks via numpy's legacy global RNG.
KERNEL_LOCK=Lock()


@lru_cache(maxsize=1)
def lime_training():
    return generate()[0][:40000:8,EDITABLE].astype(float)


def explain(predict,row,references,weights,sensitive,limits,probability,progress=lambda stage, **metrics: None, *, seed=17):
    sample=row[EDITABLE]
    def restore(batch):
        full=np.empty((len(batch),len(FIELDS)))
        full[:,EDITABLE]=batch
        full[:,DERIVED]=ratio(full[:,6],full[:,2],full[:,13],full[:,14])
        return full
    counts={"shap":0,"lime":0}
    def shap_scores(batch):
        counts["shap"]+=len(batch)
        return predict(restore(batch)).astype(float)
    def lime_scores(batch):
        full=restore(batch)
        for i in EDITABLE:
            full[:,i]=np.clip(full[:,i],*limits[i])
            if i in COUNT_FIELDS:
                full[:,i]=np.rint(full[:,i])
        full[:,DERIVED]=ratio(full[:,6],full[:,2],full[:,13],full[:,14])
        counts["lime"]+=len(full)
        p=predict(full).astype(float)
        return np.column_stack((1-p,p))

    def term(i,coefficient):
        return dict(field=NAMES[i],sensitive=EDITABLE[i] in sensitive,pp=100*float(coefficient))

    progress("Running KernelSHAP")
    start=perf_counter()
    background=DenseData(references[:,EDITABLE],NAMES,None,weights.copy())
    kernel=shap.KernelExplainer(shap_scores,background)
    with KERNEL_LOCK:
        state=np.random.get_state()
        try:
            np.random.seed(seed)
            phi=kernel.shap_values(sample,nsamples=512,l1_reg=0,silent=True)
        finally:
            np.random.set_state(state)
    contributions=sorted((term(i,value) for i,value in enumerate(phi)),key=lambda t:-abs(t["pp"]))
    shap_result=dict(terms=contributions,baseline=float(kernel.expected_value),rows=counts["shap"],
                     background_rows=len(references),coalitions=int(getattr(kernel,"nsamplesAdded",0)),
                     elapsed_ms=1000*(perf_counter()-start))
    progress("Running LIME", shap=shap_result)
    start=perf_counter()
    lime=LimeTabularExplainer(lime_training(),feature_names=NAMES,class_names=["repayment","default"],
                              categorical_features=[EDITABLE.index(i) for i in (5,7,17,18)],
                              discretize_continuous=True,random_state=seed,feature_selection="none")
    fit=lime.explain_instance(sample,lime_scores,labels=(1,),num_features=len(sample),num_samples=2000)
    terms=[dict(**term(i,v),condition=condition) for (i,v),(condition,_) in
           zip(fit.local_exp[1],fit.as_list(label=1),strict=True)]
    terms.sort(key=lambda term:-abs(term["pp"]))
    approximation=float(fit.local_pred[0])
    lime_result=dict(terms=terms,r2=float(fit.score),approximation=approximation,
                     error_pp=100*(approximation-probability),rows=counts["lime"],perturbations=counts["lime"],
                     elapsed_ms=1000*(perf_counter()-start))
    return shap_result,lime_result
