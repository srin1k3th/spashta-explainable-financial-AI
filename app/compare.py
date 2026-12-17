"""Cross-checks for the bank console, adapted from the `shap` branch prototype.

What it adds on top of the Loans engine (group Shapley + Confirmed-driver test):
  1. M2, a challenger model: XGBoost + LightGBM + MLP stacked with a logistic meta-learner
     (the shap branch's recipe), retrained on OUR synthetic train split. Used only to compare
     with M1 (AUC, approval rate, how often the two disagree, and per-applicant agreement).
     It never decides anything.
  2. KernelSHAP and LIME on M1, for one decision, through the counted socket: same background
     (the 20 weighted near-cut-off medoids), FOIR re-derived for every synthetic row. Shows
     whether the standard methods agree with our top reason, and whether their top reasons
     pass our deletion test.
  3. Fix robustness: the suggested fix re-scored on 5 jittered copies (+-2% on numeric inputs);
     "fragile" when fewer than 5 still pass (the shap branch's recourse check).
  4. Two extra record screens from the shap branch detector: stated income vs statement credits
     (more than 3x apart) and duplicate bureau enquiries (same date and lender). Officer-only
     notes; they do not change the decision.

Build once (never during the demo):
    python -m app.compare train            # writes app/out/m2_stack.joblib and m2_meta.json
    python -m app.compare bench --n 30     # writes app/out/compare_bench.json
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from collections import Counter
from functools import lru_cache
from pathlib import Path
from statistics import median

import numpy as np

from loans.core.features import decode, emi, encode
from loans.core.schema import load_schema

OUT = Path(__file__).with_name("out")
M2_PATH = OUT / "m2_stack.joblib"
M2_META = OUT / "m2_meta.json"
BENCH = OUT / "compare_bench.json"
SEED = 17


def _schema_bits():
    s = load_schema()
    names = s.input_names
    feats = s.features
    foir = names.index("foir_after_loan")
    editable = [i for i in range(len(names)) if i != foir]
    cat = [i for i, f in enumerate(feats) if f["type"] == "categorical"]
    sensitive = {f["name"] for f in feats if f.get("sensitive")}
    apr = s.constants["new_loan_apr"]
    return names, feats, foir, editable, cat, sensitive, apr


def _emi_vec(p, n, apr):
    r = apr / 12.0
    g = (1 + r) ** np.asarray(n, float)
    return np.asarray(p, float) * r * g / (g - 1)


def _rederive(x0: np.ndarray, rows: np.ndarray) -> np.ndarray:
    """FOIR for each row, keeping the applicant's existing EMIs (same rule as features.rederive)."""
    names, _, foir, *_rest, apr = _schema_bits()
    inc, amt, ten = names.index("monthly_income"), names.index("loan_amount"), names.index("loan_tenure_months")
    existing = x0[foir] * x0[inc] - emi(x0[amt], x0[ten], apr)
    out = rows.copy()
    out[:, foir] = (existing + _emi_vec(out[:, amt], out[:, ten], apr)) / np.maximum(out[:, inc], 1.0)
    return out


# ------------------------------------------------------------------ 1. challenger model
def _stack():
    from lightgbm import LGBMClassifier
    from sklearn.ensemble import StackingClassifier
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import StratifiedKFold
    from sklearn.neural_network import MLPClassifier
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from xgboost import XGBClassifier

    models = [("xgb", XGBClassifier(n_estimators=90, max_depth=3, n_jobs=1, random_state=SEED)),
              ("lgbm", LGBMClassifier(n_estimators=90, num_leaves=15, n_jobs=1, verbosity=-1, random_state=SEED)),
              ("mlp", make_pipeline(StandardScaler(), MLPClassifier(hidden_layer_sizes=(24,), early_stopping=True,
                                                                    random_state=SEED)))]
    return StackingClassifier(models, final_estimator=LogisticRegression(), stack_method="predict_proba",
                              cv=StratifiedKFold(5, shuffle=True, random_state=SEED), n_jobs=1)


def train():
    import joblib
    from sklearn.linear_model import LogisticRegression
    from sklearn.metrics import roc_auc_score
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from threadpoolctl import threadpool_limits

    from loans.core.adapter import load_m1
    from loans.data.api import load_split

    OUT.mkdir(exist_ok=True)
    tr, te, ca = (load_split(s) for s in ("train", "test", "calib"))
    xtr, xte, xca = encode(tr), encode(te), encode(ca)
    ytr, yte = tr["default"].to_numpy(), te["default"].to_numpy()
    t0 = time.perf_counter()
    with threadpool_limits(limits=1):
        stack = _stack().fit(xtr, ytr)
        logistic = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500)).fit(xtr, ytr)
    fit_s = time.perf_counter() - t0
    joblib.dump(stack, M2_PATH)
    m1, m1_meta = load_m1()

    def summary(predict):
        thr = float(np.quantile(predict(xca), 0.55))
        p = predict(xte)
        times = []
        for _ in range(21):
            a = time.perf_counter(); predict(xte[:100]); times.append((time.perf_counter() - a) * 1000)
        return dict(auc=float(roc_auc_score(yte, p)), threshold_prob=thr, approval=float(np.mean(p < thr)),
                    batch_100_ms_p50=float(median(times[1:]))), p < thr

    m2_s, m2_ok = summary(lambda X: stack.predict_proba(X)[:, 1])
    lr_s, lr_ok = summary(lambda X: logistic.predict_proba(X)[:, 1])
    p1 = m1.predict_proba(xte)
    m1_ok = np.log(p1 / (1 - p1)) < m1_meta["threshold_logodds"]
    m1_times = []
    for _ in range(21):
        a = time.perf_counter(); m1.predict_proba(xte[:100]); m1_times.append((time.perf_counter() - a) * 1000)
    meta = dict(
        model="M2", label="Challenger (stack)", seed=SEED, recipe="XGBoost + LightGBM + MLP(24), logistic meta-learner, 5-fold out-of-fold",
        source="adapted from branch shap (fixtures/train_stack.py), retrained on loans/data train split",
        sha256=hashlib.sha256(M2_PATH.read_bytes()).hexdigest(), n_train=int(len(ytr)), n_test=int(len(yte)),
        fit_seconds=round(fit_s, 1),
        models=dict(
            M1=dict(auc=float(roc_auc_score(yte, p1)), approval=float(m1_ok.mean()),
                    threshold_logodds=float(m1_meta["threshold_logodds"]), batch_100_ms_p50=float(median(m1_times[1:]))),
            M2=m2_s, logistic=lr_s),
        agreement=dict(
            m1_vs_m2=float(np.mean(m1_ok == m2_ok)),
            m1_declines_m2_approves=int(np.sum(~m1_ok & m2_ok)),
            m1_approves_m2_declines=int(np.sum(m1_ok & ~m2_ok)),
            m1_vs_logistic=float(np.mean(m1_ok == lr_ok))),
    )
    M2_META.write_text(json.dumps(meta, indent=2))
    print(json.dumps(meta, indent=2))
    return meta


@lru_cache(maxsize=1)
def challenger():
    """(meta, predict_proba) or None if `python -m app.compare train` has not been run."""
    if not (M2_PATH.exists() and M2_META.exists()):
        return None
    import joblib
    model = joblib.load(M2_PATH)
    meta = json.loads(M2_META.read_text())
    return meta, (lambda X: model.predict_proba(np.asarray(X, float))[:, 1])


def challenger_meta():
    c = challenger()
    return c[0] if c else None


# ------------------------------------------------------------------ 2. SHAP and LIME on M1
@lru_cache(maxsize=1)
def _lime_training():
    from loans.data.api import load_split
    _, _, _, editable, *_ = _schema_bits()
    return encode(load_split("train"))[::8][:, editable]


def shap_lime(engine, x: np.ndarray, decision_id: str, seed: int = SEED, lime_samples: int = 2000) -> dict:
    """KernelSHAP (512 coalitions, 20 weighted medoids) and LIME (2,000 samples) on M1, in log-odds."""
    import shap
    from lime.lime_tabular import LimeTabularExplainer
    from shap.utils._legacy import DenseData

    names, feats, foir, editable, cat, sensitive, _ = _schema_bits()
    x = np.asarray(x, float)
    ed_names = [names[i] for i in editable]
    lo = np.array([f.get("min", -np.inf) for f in feats], float)
    hi = np.array([f.get("max", np.inf) if f["type"] != "categorical" and f["type"] != "ordinal"
                   else len(f.get("levels", [])) - 1 for f in feats], float)

    def full(batch):
        rows = np.repeat(x[None, :], len(batch), axis=0)
        rows[:, editable] = batch
        return _rederive(x, rows)

    def m1(batch, step):
        return engine.sock.score(full(np.atleast_2d(batch)), step=step, decision_id=decision_id)

    ref = engine.reference
    t0 = time.perf_counter()
    background = DenseData(ref.medoids[:, editable], ed_names, None, ref.weights / ref.weights.sum())
    kernel = shap.KernelExplainer(lambda b: m1(b, "benchmark_shap"), background)
    state = np.random.get_state()
    try:
        np.random.seed(seed)
        phi = np.asarray(kernel.shap_values(x[editable], nsamples=512, l1_reg=0, silent=True), float).ravel()
    finally:
        np.random.set_state(state)
    shap_ms = (time.perf_counter() - t0) * 1000
    shap_terms = sorted(({"feature": n, "value": float(v), "sensitive": n in sensitive} for n, v in zip(ed_names, phi)),
                        key=lambda t: -abs(t["value"]))

    t0 = time.perf_counter()
    from loans.core.counted import sigmoid

    def lime_fn(batch):
        b = np.clip(batch, lo[editable], hi[editable])
        for k, i in enumerate(editable):
            if feats[i]["type"] != "numeric" or names[i] in ("active_loans", "enquiries_6m", "emi_bounces_6m", "city_tier"):
                b[:, k] = np.rint(b[:, k])
        p = sigmoid(m1(b, "benchmark_lime"))
        return np.column_stack((1 - p, p))

    cat_ed = [editable.index(i) for i in cat if i in editable]
    lime = LimeTabularExplainer(_lime_training(), feature_names=ed_names, class_names=["repay", "default"],
                                categorical_features=cat_ed, discretize_continuous=True, random_state=seed,
                                feature_selection="none")
    fit = lime.explain_instance(x[editable], lime_fn, labels=(1,), num_features=len(editable), num_samples=lime_samples)
    conds = dict(fit.as_list(label=1))
    lime_terms = sorted(({"feature": ed_names[i], "value": float(v), "sensitive": ed_names[i] in sensitive,
                          "condition": c} for (i, v), c in zip(fit.local_exp[1], conds)),
                        key=lambda t: -abs(t["value"]))
    lime_ms = (time.perf_counter() - t0) * 1000
    p_model = float(sigmoid(engine.sock.score(x[None, :], step="other", decision_id=decision_id))[0])
    rows = engine.sock.rows(decision_id)
    return dict(
        shap=dict(terms=shap_terms, baseline=float(kernel.expected_value), sum=float(phi.sum()), units="log-odds",
                  coalitions=512, background="20 weighted near-cut-off medoids", rows=rows.get("benchmark_shap", 0),
                  ms=round(shap_ms, 1)),
        lime=dict(terms=lime_terms, r2=float(fit.score), approximation=float(fit.local_pred[0]),
                  error_pp=100 * (float(fit.local_pred[0]) - p_model), units="probability", samples=lime_samples,
                  rows=rows.get("benchmark_lime", 0), ms=round(lime_ms, 1)),
    )


def _top_risk(terms, sensitive_ok=False):
    pos = [t for t in terms if t["value"] > 0 and (sensitive_ok or not t["sensitive"])]
    return [t["feature"] for t in sorted(pos, key=lambda t: -t["value"])]


def _passes(decision: dict, feature: str) -> bool | None:
    """Would this feature pass our deletion bar? Uses the stored deletion CI and the decision's bar."""
    off = decision.get("officer") or {}
    dels = off.get("deletions") or {}
    reasons = decision.get("reasons") or []
    if not reasons or feature not in dels:
        return None
    t = reasons[0]["test"]
    bar = max(t["tau"], t["ref_class_p90"])
    return bool(dels[feature]["ci90"][0] > bar)


# FOIR is re-derived from these, so SHAP/LIME credit them instead of FOIR itself.
FOIR_PARTS = {"loan_amount", "loan_tenure_months", "monthly_income"}


def same_reason(ours: str, theirs: str) -> bool:
    return ours == theirs or (ours == "foir_after_loan" and theirs in FOIR_PARTS)


def agreement(decision: dict, sl: dict) -> dict:
    ours = [r["feature"] for r in decision.get("reasons", [])]
    confirmed = [r["feature"] for r in decision.get("reasons", []) if r["status"] == "confirmed"]
    s_top, l_top = _top_risk(sl["shap"]["terms"]), _top_risk(sl["lime"]["terms"])
    out = dict(our_top=ours[:1], our_confirmed=confirmed, shap_top3=s_top[:3], lime_top3=l_top[:3],
               shap_agrees_top=bool(ours and s_top and same_reason(ours[0], s_top[0])),
               lime_agrees_top=bool(ours and l_top and same_reason(ours[0], l_top[0])),
               foir_note=bool(ours and ours[0] == "foir_after_loan"),
               shap_top3_pass=[{"feature": f, "passes": _passes(decision, f)} for f in s_top[:3]],
               lime_top3_pass=[{"feature": f, "passes": _passes(decision, f)} for f in l_top[:3]])
    return out


# ------------------------------------------------------------------ 3. fix robustness
def fix_robustness(engine, x: np.ndarray, decision: dict, decision_id: str, n: int = 5) -> dict | None:
    fix = decision.get("fix")
    if not fix or not fix.get("changes"):
        return None
    names, feats, foir, editable, cat, sensitive, _ = _schema_bits()
    row = decode(np.asarray(x, float)[None, :])[0]
    for c in fix["changes"]:
        row[c["field"]] = c["to"]
    fixed = _rederive(np.asarray(x, float), encode([row]))[0]
    rng = np.random.default_rng(SEED)
    jit = np.repeat(fixed[None, :], n, axis=0)
    for i, f in enumerate(feats):
        if f["type"] == "numeric" and f["name"] not in sensitive and i != foir:
            jit[:, i] = jit[:, i] * rng.uniform(0.98, 1.02, n)
            if f["name"] in ("active_loans", "enquiries_6m", "emi_bounces_6m", "loan_tenure_months"):
                jit[:, i] = np.rint(jit[:, i])
    jit = _rederive(np.asarray(x, float), jit)
    z = engine.sock.score(jit, step="benchmark_fix", decision_id=decision_id)
    passes = int(np.sum(z < engine.threshold))
    return dict(trials=n, passes=passes, fragile=passes < n, jitter="+-2% on numeric non-sensitive inputs",
                margins=[float(v - engine.threshold) for v in z])


# ------------------------------------------------------------------ 4. extra record screens
def screens(applicant: dict) -> list[dict]:
    out = []
    stated = applicant["application"].get("monthly_income")
    credits = (applicant.get("statement") or {}).get("monthly_credits") or []
    if stated and credits:
        med = float(median(credits))
        if med > 0 and (stated > 3 * med or med > 3 * stated):
            out.append(dict(rule="income_ratio", detail=f"stated income {stated:,.0f} vs median statement credit {med:,.0f} (more than 3x apart)"))
    enq = (applicant.get("bureau") or {}).get("enquiries") or []
    dup = Counter((e.get("date"), e.get("lender")) for e in enq)
    extra = sum(k - 1 for k in dup.values() if k > 1)
    if extra:
        out.append(dict(rule="duplicate_enquiry", detail=f"{extra} enquiry(ies) repeat the same date and lender; the 6-month count may be overstated"))
    return out


# ------------------------------------------------------------------ one decision
def compare_decision(engine, applicant: dict, x: np.ndarray, decision: dict) -> dict:
    did = f"{decision['decision_id']}-compare"
    t0 = time.perf_counter()
    sl = shap_lime(engine, x, did)
    out = dict(decision_id=decision["decision_id"], **sl, agreement=agreement(decision, sl),
               fix_robustness=fix_robustness(engine, x, decision, did), screens=screens(applicant))
    c = challenger()
    if c:
        meta, predict = c
        p2 = float(predict(np.asarray(x, float)[None, :])[0])
        m2_ok = p2 < meta["models"]["M2"]["threshold_prob"]
        out["challenger"] = dict(model=meta["label"], prob_default=p2, threshold_prob=meta["models"]["M2"]["threshold_prob"],
                                 outcome="approved" if m2_ok else "denied",
                                 agrees=(("approved" if m2_ok else "denied") == decision["outcome"]))
    else:
        out["challenger"] = None
    out["seconds"] = round(time.perf_counter() - t0, 2)
    return out


# ------------------------------------------------------------------ benchmark over denials
def bench(n: int = 30, reruns: int = 5) -> dict:
    from app import loan_demo as L
    from loans.core.features import to_model_row
    from loans.data.api import get_applicant, load_split

    eng = L.engine()
    ids = [a for a in load_split("test")["applicant_id"]]
    picked, rows = [], []
    t_start = time.perf_counter()
    for aid in ids:
        if len(picked) >= n:
            break
        a = get_applicant(aid)
        x = encode([to_model_row(a)])[0]
        if eng.score(x) < eng.threshold:
            continue
        t0 = time.perf_counter()
        d = eng.explain(x, applicant_id=aid)
        ours_s = time.perf_counter() - t0
        ours_rows = sum(eng.sock.rows(d["decision_id"]).values())
        did = f"{d['decision_id']}-bench"
        runs = []
        for k in range(reruns):
            runs.append(shap_lime(eng, x, f"{did}-{k}", seed=SEED + k, lime_samples=1000 if k else 2000))
        first = runs[0]
        ag = agreement(d, first)
        s_tops = [tuple(_top_risk(r["shap"]["terms"])[:3]) for r in runs]
        l_tops = [tuple(_top_risk(r["lime"]["terms"])[:3]) for r in runs]
        picked.append(aid)
        rows.append(dict(
            applicant_id=aid,
            ours_confirmed=bool(any(r["status"] == "confirmed" for r in d["reasons"])),
            ours_rows=ours_rows, ours_s=ours_s,
            shap_rows=first["shap"]["rows"], shap_s=first["shap"]["ms"] / 1000,
            lime_rows=first["lime"]["rows"], lime_s=first["lime"]["ms"] / 1000,
            shap_agrees=ag["shap_agrees_top"], lime_agrees=ag["lime_agrees_top"],
            shap_top_pass=(ag["shap_top3_pass"][0]["passes"] if ag["shap_top3_pass"] else None),
            lime_top_pass=(ag["lime_top3_pass"][0]["passes"] if ag["lime_top3_pass"] else None),
            shap_stable=all(s[:1] == s_tops[0][:1] for s in s_tops), shap_stable3=all(s == s_tops[0] for s in s_tops),
            lime_stable=all(s[:1] == l_tops[0][:1] for s in l_tops), lime_stable3=all(s == l_tops[0] for s in l_tops),
            lime_r2=first["lime"]["r2"]))
        print(aid, rows[-1]["shap_agrees"], rows[-1]["lime_agrees"], round(time.perf_counter() - t_start, 1), "s")

    def rate(k):
        v = [r[k] for r in rows if r[k] is not None]
        return (sum(v) / len(v)) if v else None

    def p(k, q):
        return float(np.percentile([r[k] for r in rows], q))

    report = dict(
        n=len(rows), reruns=reruns, model="M1", computed=time.strftime("%Y-%m-%d %H:%M"),
        methods=dict(
            ours=dict(name="Group Shapley + Confirmed-driver test", stable_top=None, rows_p50=p("ours_rows", 50),
                      rows_p95=p("ours_rows", 95), seconds_p50=p("ours_s", 50), with_confirmed=rate("ours_confirmed"),
                      note="deterministic by construction (fixed medoids and seeds); not re-measured here"),
            shap=dict(name="KernelSHAP (512 coalitions)", agrees_with_our_top=rate("shap_agrees"),
                      top_passes_our_test=rate("shap_top_pass"), stable_top=rate("shap_stable"),
                      stable_top3=rate("shap_stable3"), rows_p50=p("shap_rows", 50), seconds_p50=p("shap_s", 50)),
            lime=dict(name="LIME (2,000 samples)", agrees_with_our_top=rate("lime_agrees"),
                      top_passes_our_test=rate("lime_top_pass"), stable_top=rate("lime_stable"),
                      stable_top3=rate("lime_stable3"), rows_p50=p("lime_rows", 50), seconds_p50=p("lime_s", 50),
                      r2_p50=p("lime_r2", 50))),
        rows=rows, runtime_s=round(time.perf_counter() - t_start, 1),
        note="Seeded synthetic test split, first N applicants M1 declines. Reruns change only the SHAP/LIME seed "
             "(LIME reruns use 1,000 samples). 'Passes our test' uses the stored deletion CI against the decision's bar.")
    OUT.mkdir(exist_ok=True)
    BENCH.write_text(json.dumps(report, indent=2))
    print(json.dumps(report["methods"], indent=2))
    return report


def bench_report():
    return json.loads(BENCH.read_text()) if BENCH.exists() else None


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["train", "bench"])
    ap.add_argument("--n", type=int, default=30)
    a = ap.parse_args()
    train() if a.cmd == "train" else bench(a.n)
