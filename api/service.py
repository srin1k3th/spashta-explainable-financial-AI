from functools import lru_cache
from itertools import combinations
from math import comb
import numpy as np
from scipy.spatial.distance import cdist
from fixtures.models import CASES, fixture
from engine.recourse.grid import find_options


@lru_cache(maxsize=4)
def analyse(key):
    c = CASES[key]
    x = np.array(c["x"])
    model, reference = fixture(c)
    cache = {}
    requests = []
    def raw(rows):
        rows = np.asarray(rows)
        keys = [tuple(r) for r in rows]
        missing = list(dict.fromkeys(k for k in keys if k not in cache))
        if missing:
            cache.update(zip(missing, model(np.array(missing))))
        requests.append([len(rows),len(missing)])
        return np.asarray([cache[k] for k in keys])
    ranking = "products" in c
    original = raw([x])[0]
    winner = int(np.argmax(original)) if ranking else None
    def score(rows):
        values = raw(rows)
        return values[:,winner]-values[:,2] if ranking else values
    baseline = float(score([x])[0])
    scores = score(reference)
    good = np.flatnonzero(scores < 0)
    pool = reference[good[np.argsort(scores[good])[-max(20,len(good)//10):]]]
    # Partition around 20 actual observations and refine cluster medoids.
    distance = cdist(pool,pool)
    centers = np.linspace(0,len(pool)-1,20,dtype=int)
    for _ in range(10):
        cluster = distance[:,centers].argmin(axis=1)
        updated = centers.copy()
        for j in range(20):
            idx = np.flatnonzero(cluster==j)
            if len(idx):
                updated[j] = idx[distance[np.ix_(idx,idx)].sum(axis=1).argmin()]
        if np.array_equal(updated,centers):
            break
        centers = updated
    w = np.bincount(distance[:,centers].argmin(axis=1),minlength=20)/len(pool)
    refs = pool[centers]
    v = {}
    for mask in range(32):
        chosen = np.array([bool(mask & (1<<j)) for j in range(5)])
        v[mask] = float(w @ score(np.where(chosen,x,refs)))
    phi = [sum((v[m|1<<j]-v[m])/(5*comb(4,m.bit_count())) for m in range(32) if not m & 1<<j) for j in range(5)]
    total = sum(max(0,p) for p in phi)
    candidates = sorted((j for j in range(5) if j not in c["sensitive"] and phi[j]>0),key=lambda j:-phi[j])[:3]
    deltas = []
    for j in range(5):
        donor = reference[np.abs(reference[:,j]-x[j])>1e-8]
        idx = np.argsort(((np.delete(donor-x,j,axis=1))**2).sum(axis=1))[:20]
        rows = np.tile(x,(20,1))
        rows[:,j] = donor[idx,j]
        deltas.append(baseline-score(rows))
    threshold = max(.1*total,np.percentile([np.mean(deltas[j]) for j in range(5) if j not in candidates],90))
    rng = np.random.default_rng(17)
    reasons = []
    for j in candidates:
        low = np.percentile(rng.choice(deltas[j],(1000,20)).mean(axis=1),5)
        consistent = v[31] > v[31 ^ (1<<j)]
        if consistent or low > threshold:
            reasons.append(dict(field=c["fields"][j],confirmed=bool(consistent and low>threshold),share=round(phi[j]/total,1)))
    errors = []
    corrected = None
    if "issue" in c:
        j,value,*label = c["issue"]
        row=x.copy()
        row[j]=value
        corrected=float(score([row])[0])
        errors.append(dict(label=label,matters=bool(total and (baseline-corrected)/total>=.15)))
    def margins(rows):
        a = raw([[r[j] for j in range(5)] for r in rows])
        return a[:,[0,1,3]].max(axis=1)-a[:,2] if ranking else a
    def jitter(row,rng):
        return {j:np.clip(a+rng.uniform(-.02,.02),0,1) if j in c["actions"] else a for j,a in row.items()}
    options=find_options(dict(enumerate(x)),{j:[0,.25,.5,.75,1] for j in c["actions"]},c["sensitive"],dict,margins,jitter,seed=17)
    offers = [c["products"][i] for i in np.argsort(-original)] if ranking else []
    flag=False
    for j in c["sensitive"]:
        row=x.copy()
        row[j]=1-row[j]
        changed=raw([row])[0]
        if ranking:
            flag |= c["products"][np.argmax(changed)][2]<offers[0][2] and abs(score([row])[0]-baseline)>=.3
        else:
            flag |= (changed>=0)!=(baseline>=0)
    diff=v[31]-v[0]
    return dict(id=key, outcome=(offers[0][:2] if ranking else c["outcomes"][int(baseline>=0)]),reasons=reasons,errors=errors,offers=offers,
                inputs=[dict(field=f,band=int(min(2,a*3))) for f,a in zip(c["fields"],x)],
                options=[dict(changes=[dict(field=c["fields"][j],band=int(min(2,a*3))) for j,a in o.changes.items()],fragile=bool(o.fragile)) for o in options],
                flag=bool(flag),corrected=corrected,baseline=baseline,groups=dict(enumerate(phi)),difference=diff,
                reconciliation=abs(diff-sum(phi)),rows=len(cache),batches=len(requests))
