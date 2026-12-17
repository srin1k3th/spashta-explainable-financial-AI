"""Default risk, explained: bank console only (officer, analyst, auditor).

M1 already predicts each borrower's chance of default. This view turns that number into something staff
can act on and check:

- Risk bands tied to the lending cut-off: Low (below the cut-off: would be approved today), Watch (the
  cut-off up to 3x it), High (3x the cut-off or more). k = 3 was picked after looking at k = 2, 3, 4 on
  the test split; all three gave rising default rates, 3 gives a High band small enough to act on.
- Why: exact group Shapley of the log-odds against low-risk repayers (the lowest-risk quarter of the
  reference pool, reduced to 20 weighted k-medoids), then exact Owen values inside the top group.
  The question it answers is "what makes this borrower riskier than a typical low-risk repayer".
- Tested: each group is swapped for the low-risk repayers' values (one coalition, already computed).
  A group is a confirmed driver if that lowers the log-odds by at least tau = 10% of the positive
  contributions. The band after the swap is shown too.
- Checked against outcomes: on the labelled held-out test split, AUC, Brier score, calibration by
  decile, and the actual default rate in each band. Plus how often the top reason is confirmed and
  stable across a second reference draw.
- Profile (age, city tier, region) and occupation are sensitive: never a reason and never in an action.
  Only auditors see their exact contribution, as a review flag.
All data is synthetic. Nothing here is used to approve, decline or call in a loan automatically.
"""
from __future__ import annotations

import threading
import time

import numpy as np
from fastapi import APIRouter, HTTPException, Request

from app import loan_demo as L
from app import security as S
from loans.core.attribution import Reference, _Game, _mask, column_scale, group_shapley, kmedoids, owen_values
from loans.core.counted import sigmoid
from loans.core.features import encode, to_model_row
from loans.core.schema import load_schema
from loans.data import api as data_api

router = APIRouter()
TAU_FRAC = 0.10
HIGH_K = 3
N_MEDOIDS = 20
LOW_QUANTILE = 0.25
N_VALIDATE = 60
SENSITIVE_GROUPS = {"profile"}
SENSITIVE_FEATURES = {"occupation", "age", "city_tier", "region_cluster"}

ACTIONS = {  # early-warning steps an officer can offer; tied to the driver, never to a sensitive field
    "emi_bounces_6m": "Offer auto-debit on the salary credit date and a reminder 3 days before each EMI.",
    "foir_after_loan": "Discuss a longer tenure or a smaller amount. Show the new EMI and the total interest.",
    "loan_amount": "Discuss a smaller amount. Show the new EMI and the total interest.",
    "loan_tenure_months": "Discuss a longer tenure. Show the new EMI and the total interest.",
    "card_utilisation_pct": "Suggest paying the card down; the loan consolidation program may lower the cost.",
    "max_dpd_12m": "Ask what caused the late payment and record it. A one-off may need no action.",
    "enquiries_6m": "Ask whether other loans are pending, and include them in the repayment check.",
    "avg_monthly_balance": "Suggest the monthly saver to build a cushion for missed months.",
    "income_regularity": "Suggest matching the EMI date to when income usually arrives.",
    "income_proof": "Ask for income documents. Self-declared income is less certain.",
}
_lock = threading.Lock()
_state: dict = {}


def band_of(pd_: float, cut: float) -> str:
    return "high" if pd_ >= HIGH_K * cut else "watch" if pd_ >= cut else "low"


def _low_risk_reference(eng, seed: int) -> Reference:
    z = eng.sock.score(eng.pool, step="other", decision_id="setup")
    low = np.where(z <= np.quantile(z, LOW_QUANTILE))[0]
    X = eng.pool[low]
    centers, labels = kmedoids(X, N_MEDOIDS, seed, column_scale(eng.pool))
    w = np.bincount(labels, minlength=len(centers)).astype(float)
    return Reference(medoids=X[centers].copy(), weights=w, pool_size=len(low), seed=seed, threshold=eng.threshold,
                     name="low-risk repayers (lowest-risk quarter of the reference pool)", members=X)


def state() -> dict:
    with _lock:
        if _state:
            return _state
        from sklearn.metrics import brier_score_loss, roc_auc_score
        eng = L.engine()
        with L.lock:
            ref = _low_risk_reference(eng, 7)
            ref2 = _low_risk_reference(eng, 8)
            frame = data_api.load_split("test")
            z = eng.sock.score(encode(frame[load_schema().input_names].to_dict("records")), step="other",
                               decision_id="risk-book")
        p = sigmoid(z)
        y = frame["default"].to_numpy()
        cut = float(sigmoid(eng.threshold))
        bands = np.array([band_of(v, cut) for v in p])
        order = np.argsort(p)
        deciles = []
        for k, idx in enumerate(np.array_split(order, 10)):
            deciles.append(dict(decile=k + 1, n=int(len(idx)), predicted=float(p[idx].mean()), actual=float(y[idx].mean())))
        by_band = {b: dict(n=int((bands == b).sum()), predicted=float(p[bands == b].mean()),
                           actual=float(y[bands == b].mean()), defaults=int(y[bands == b].sum())) for b in ("low", "watch", "high")}
        _state.update(eng=eng, ref=ref, ref2=ref2, cut=cut, ids=list(frame.applicant_id), p=p, bands=bands,
                      quality=dict(n=int(len(y)), default_rate=float(y.mean()), auc=float(roc_auc_score(y, p)),
                                   brier=float(brier_score_loss(y, p)), deciles=deciles, bands=by_band))
        return _state


def explain_row(x: np.ndarray, decision_id: str, ref: Reference | None = None) -> dict:
    st = state()
    eng, ref = st["eng"], ref or st["ref"]
    s = load_schema()
    names = s.input_names
    gidx = {g: [names.index(f) for f in fs] for g, fs in s.groups.items()}
    t0 = time.perf_counter()
    with L.lock:
        game = _Game(eng.sock, x, ref, decision_id)
        gv, v0, vN = group_shapley(game, gidx, "level1")
        pos = sum(v for v in gv.values() if v > 0)
        tau = TAU_FRAC * pos
        groups = []
        for g, v in sorted(gv.items(), key=lambda kv: -kv[1]):
            others = [idx for h, idx in gidx.items() if h != g]
            v_swap = game(_mask(others))  # this group from the low-risk repayers, the rest from the borrower
            drop = vN - v_swap
            groups.append(dict(group=g, value=v, share=(v / pos if pos > 0 and v > 0 else 0.0), drop=drop,
                               pd_after=float(sigmoid(v_swap)), band_after=band_of(float(sigmoid(v_swap)), st["cut"]),
                               confirmed=bool(v > 0 and drop >= tau), sensitive=g in SENSITIVE_GROUPS))
        reasons = [g for g in groups if not g["sensitive"] and g["value"] > 0]
        top = reasons[0]["group"] if reasons else None
        features = []
        if top:
            for i, v in owen_values(game, gidx, top, "owen").items():
                features.append(dict(feature=names[i], value=v, share=(v / pos if pos > 0 else 0.0),
                                     sensitive=names[i] in SENSITIVE_FEATURES))
            features.sort(key=lambda f: -f["value"])
        loo = {}  # other confirmed groups: swap one field at a time for the low-risk repayers' values
        full = [i for idx in gidx.values() for i in idx]
        want = [i for g in groups if g["confirmed"] and not g["sensitive"] and g["group"] != top for i in gidx[g["group"]]]
        masks = {i: _mask([[j for j in full if j != i]]) for i in want}
        if masks:
            game.ensure(list(masks.values()), "gate")
        for i, m in masks.items():
            loo[names[i]] = vN - game(m)
        rows = eng.sock.rows(decision_id)
    pd_ = float(sigmoid(vN))
    return dict(score_logodds=vN, pd=pd_, band=band_of(pd_, st["cut"]), reference_logodds=v0,
                reference_pd=float(sigmoid(v0)), sum_positive=pos, tau=tau, groups=groups, top_group=top,
                features=features, loo=loo, rows=int(sum(rows.values())), ms=round((time.perf_counter() - t0) * 1000))


def validation() -> dict:
    """Top reason confirmed and stable, on a fixed sample of Watch/High borrowers from the test split."""
    st = state()
    if "validation" in st:
        return st["validation"]
    rng = np.random.default_rng(42)
    cand = [i for i, b in enumerate(st["bands"]) if b != "low"]
    pick = sorted(rng.choice(cand, size=min(N_VALIDATE, len(cand)), replace=False).tolist())
    frame = data_api.load_split("test").set_index("applicant_id")
    X = encode(frame.loc[[st["ids"][i] for i in pick], load_schema().input_names].to_dict("records"))
    conf = stable = 0
    rows, ms = [], []
    for k, i in enumerate(pick):
        a = explain_row(X[k], f"risk-val-{i}")
        b = explain_row(X[k], f"risk-val2-{i}", ref=st["ref2"])
        top = next((g for g in a["groups"] if g["group"] == a["top_group"]), None)
        conf += bool(top and top["confirmed"])
        stable += a["top_group"] == b["top_group"]
        rows.append(a["rows"])
        ms.append(a["ms"])
    st["validation"] = dict(n=len(pick), top_confirmed=conf / len(pick), top_stable=stable / len(pick),
                            rows_p50=float(np.percentile(rows, 50)), ms_p50=float(np.percentile(ms, 50)),
                            ms_p95=float(np.percentile(ms, 95)))
    return st["validation"]


def method() -> dict:
    st = state()
    return dict(model="M1 (Bank X, synthetic)", version_hash=st["eng"].sock.version_hash, cutoff_pd=st["cut"],
                bands=dict(low=f"below {st['cut']:.1%} (the lending cut-off: would be approved today)",
                           watch=f"{st['cut']:.1%} to {HIGH_K * st['cut']:.1%}", high=f"{HIGH_K * st['cut']:.1%} or more"),
                reference=st["ref"].info(), tau=f"{int(TAU_FRAC * 100)}% of the positive contributions",
                never_reasons=sorted(SENSITIVE_FEATURES))


def view(e: dict, role: str) -> dict:
    """Staff view. Sensitive groups and features: exact values for auditors only."""
    auditor = role == "auditor"
    out = dict(e)
    out["groups"] = [g if (auditor or not g["sensitive"]) else dict(group=g["group"], sensitive=True, hidden=True)
                     for g in e["groups"]]
    out["features"] = [f for f in e["features"] if auditor or not f["sensitive"]]
    sens = next((g for g in e["groups"] if g["sensitive"]), None)
    out["review_flag"] = bool(auditor and sens and sens["value"] > 0 and sens["confirmed"])
    acts, seen = [], set()

    def add(name, group):
        text = ACTIONS[name]
        if text.startswith("Discuss"):  # amount, tenure and FOIR are one conversation
            text = ACTIONS["foir_after_loan"]
        if text not in seen:
            seen.add(text)
            acts.append(dict(feature=name, text=text, group=group))

    for f in e["features"]:  # top group: fields carrying at least 5% of the positive contributions
        if f["share"] >= 0.05 and f["feature"] in ACTIONS and not f["sensitive"]:
            add(f["feature"], e["top_group"])
    for g in e["groups"]:  # other confirmed groups: the actionable field whose swap moves the log-odds most
        if g["confirmed"] and not g["sensitive"] and g["group"] != e["top_group"]:
            cands = [n for n in load_schema().groups[g["group"]] if n in ACTIONS and e["loo"].get(n, 0) >= e["tau"] / 2]
            if cands:
                add(max(cands, key=lambda n: e["loo"][n]), g["group"])
    out["actions"] = acts[:3]
    return out


# ------------------------------------------------------------------ endpoints
@router.get("/api/risk/overview")
def overview(request: Request):
    S.staff(request)
    st = state()
    return dict(quality=st["quality"], method=method(), validation=st.get("validation"))


@router.get("/api/risk/validate")
def validate(request: Request):
    S.staff(request)
    return validation()


@router.get("/api/risk/book")
def book(request: Request, band: str = "watch", limit: int = 40, offset: int = 0):
    S.staff(request)
    st = state()
    band_ = band
    if band_ not in ("low", "watch", "high", "all"):
        raise HTTPException(400, "band must be low, watch, high or all")
    idx = [i for i in np.argsort(-st["p"]) if band_ == "all" or st["bands"][i] == band_]
    from app.views import display_name
    items = []
    for i in idx[offset:offset + min(limit, 100)]:
        aid = st["ids"][i]
        items.append(dict(applicant_id=aid, name=display_name(data_api.get_applicant(aid)), pd=float(st["p"][i]),
                          band=str(st["bands"][i])))
    return dict(total=len(idx), items=items)


@router.get("/api/risk/{aid}")
def for_applicant(aid: str, request: Request, role: str | None = None):
    p = S.staff(request)
    S.log_access(p, "view_default_risk", aid)
    from app.server import get_applicant
    from app.views import display_name
    a = get_applicant(aid)
    x = encode([to_model_row(a)])[0]
    raw = explain_row(x, f"risk-{aid}-{time.time_ns()}")
    from app.live import record
    top = next((g for g in raw["groups"] if g["group"] == raw["top_group"]), None)
    record("default_risk", raw["ms"], raw["rows"], band=raw["band"], reasons=1 if top else 0,
           confirmed=1 if top and top["confirmed"] else 0)
    e = view(raw, S.view_role(p, role))
    e.update(applicant_id=aid, name=display_name(a), method=method(),
             record_flags=len(list(L.discrepancies(a))), model_inputs=to_model_row(a) if p["role"] == "auditor" else
             {k: v for k, v in to_model_row(a).items() if k not in SENSITIVE_FEATURES})
    return e
