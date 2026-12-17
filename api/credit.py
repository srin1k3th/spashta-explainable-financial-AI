"""Officer workspace for the frozen, 19-input ONNX credit model."""
import hashlib
import json
from contextlib import closing
from functools import lru_cache
from math import comb
from pathlib import Path

import numpy as np
import onnxruntime as ort
from fastapi import APIRouter, HTTPException, Request
from scipy.special import logit
from api.explanations import explain
from data.credit import FIELDS, generate, ratio
from engine.record.store import append, connect

ROOT=Path(__file__).resolve().parents[1]
GROUPS={"Credit history":range(5),"Income and work":range(5,9),"Statement":range(9,13),"Loan request":range(13,16),"Profile":range(16,19)}
LIMITS=[(0,240),(0,180),(0,8),(0,100),(0,13),(0,4),(1,300000),(0,3),(0,600),(0,1000000),(0,6),(0,1),(0,600),(25000,1000000),(6,60),(0,1e9),(18,100),(1,3),(1,6)]
EXCLUDED={5,16,17,18}


@lru_cache
def model():
    path=ROOT/"fixtures/credit-stack.onnx"
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=1
    sess=ort.InferenceSession(str(path),opts,providers=["CPUExecutionProvider"])
    def predict(rows):
        return sess.run(None,{sess.get_inputs()[0].name:np.asarray(rows,dtype=np.float32)})[1][:,1]
    manifest=json.loads((ROOT/"eval/stack.json").read_text())
    version=hashlib.sha256(path.read_bytes()).hexdigest()
    if version != manifest["sha256"]:
        raise RuntimeError("Credit model and calibration report do not match")
    cutoff=manifest["models"]["stack"]["threshold"]
    data,_,_=generate()
    pool=data[55000:]
    scores=predict(pool)
    indices=np.flatnonzero(scores<cutoff)
    close=indices[np.argsort(scores[indices])[-max(20,len(indices)//10):]]
    from scipy.spatial.distance import cdist
    matrix=pool[close]
    distances=cdist(matrix/np.maximum(matrix.std(axis=0),1e-5),matrix/np.maximum(matrix.std(axis=0),1e-5))
    centers=np.linspace(0,len(close)-1,20,dtype=int)
    for _ in range(20):
        assignment=distances[:,centers].argmin(axis=1)
        next_centers=centers.copy()
        for i in range(20):
            ids=np.flatnonzero(assignment==i)
            if len(ids):
                next_centers[i]=ids[distances[np.ix_(ids,ids)].sum(axis=1).argmin()]
        if np.array_equal(centers,next_centers):
            break
        centers=next_centers
    weights=np.bincount(distances[:,centers].argmin(axis=1),minlength=20)/len(close)
    return predict,cutoff,matrix[centers],weights,data[40000],version


def compute(row):
    predict,cutoff,ref,weights,_,version=model()
    values=np.broadcast_to(ref,(32,*ref.shape)).copy()
    for mask in range(32):
        for j,columns in enumerate(GROUPS.values()):
            if mask & (1<<j):
                values[mask][:,columns]=row[list(columns)]
    scores=logit(np.clip(predict(values.reshape(-1,19)),1e-7,1-1e-7)).reshape(32,20)@weights
    effects=[sum((scores[m|1<<g]-scores[m])/(5*comb(4,m.bit_count())) for m in range(32) if not m&(1<<g)) for g in range(5)]
    sensitivity=[]
    trials=[]
    for j in range(19):
        if j in EXCLUDED or j==15:
            continue
        changed=np.tile(row,(len(ref),1))
        changed[:,j]=ref[:,j]
        changed[:,15]=ratio(changed[:,6],changed[:,2],changed[:,13],changed[:,14])
        sensitivity.append(j)
        trials.extend(changed)
    base=float(predict([row])[0])
    impacts=base-predict(trials).reshape(-1,20)@weights
    drivers=[{"field":FIELDS[sensitivity[i]],"change_pp":float(100*impacts[i])} for i in np.argsort(-impacts)[:3] if impacts[i]>0]
    return dict(model="Credit stack",reference_difference=float(scores[31]-scores[0]),version=version,probability=base,threshold=cutoff,denied=base>=cutoff,
                burden=float(row[15]),groups=dict(zip(GROUPS,map(float,effects))),drivers=drivers,rows=641+len(trials))


def router(path):
    api=APIRouter()
    @api.get("/api/credit")
    def form():
        sample=model()[4]
        return dict(fields=[dict(key=k,min=LIMITS[i][0],max=LIMITS[i][1]) for i,k in enumerate(FIELDS) if i!=15],example={k:float(sample[i]) for i,k in enumerate(FIELDS) if i!=15})
    @api.post("/api/credit/score")
    def score(body:dict[str,float],request:Request):
        if set(body)!=set(FIELDS)-{FIELDS[15]}:
            raise HTTPException(422,"Supply every input from the form")
        row=np.array([body.get(k,0) for k in FIELDS])
        for i,(low,high) in enumerate(LIMITS):
            if not low<=row[i]<=high or (i in {0,1,2,4,5,7,8,10,12,14,16,17,18} and not row[i].is_integer()):
                raise HTTPException(422,"Invalid "+FIELDS[i])
        row[15]=ratio(row[6],row[2],row[13],row[14])
        result=compute(row)
        predict,_,ref,weights,_,_=model()
        result["shap"],result["lime"]=explain(predict,row,ref,weights,EXCLUDED,LIMITS,result["probability"])
        result["rows"]+=result["shap"]["rows"]+result["lime"]["rows"]
        with closing(connect(path)) as db,db:
            db.execute("BEGIN IMMEDIATE")
            result["receipt"]=append(db,request.state.sid,"synthetic applicant","credit_score",{"record":body,**result})
        return result
    return api
