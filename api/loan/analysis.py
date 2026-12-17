"""Measured workbench and model checks for the active LAN credit stack."""
from math import comb
import hashlib
from time import perf_counter

import numpy as np
from scipy.special import expit, logit
from sklearn.metrics import brier_score_loss, roc_auc_score

from api.credit import EXCLUDED, GROUPS, LIMITS, application_row, representative_records, score_application
from api.explanations import explain
from api.loan.workflow import evidence_findings, offers_for
from data.credit import FIELDS, generate, ratio
from functools import lru_cache

MAX_GROUP = (1 << len(GROUPS)) - 1
DERIVED = FIELDS.index("foir_after_loan")
GROUP_MASKS = [sum(1 << j for j in group if j != DERIVED) for group in GROUPS.values()]
ALL_FIELDS = sum(GROUP_MASKS)
ACTIONS = {
    "Credit history": "Discuss missed payments, pending loans, or a smaller request.",
    "Income and work": "Review income records and a payment date that matches receipts.",
    "Statement": "Discuss an instalment reminder or a buffer for irregular months.",
    "Loan request": "Compare a smaller amount and longer term, including total interest.",
}


def with_burden(rows):
    rows[..., DERIVED] = ratio(rows[..., 6], rows[..., 2], rows[..., 13], rows[..., 14])
    return rows


def masks_for_groups(group_mask):
    return sum(mask for i, mask in enumerate(GROUP_MASKS) if group_mask & (1 << i))


class Game:
    def __init__(self, predict, row, ref, weights):
        self.predict, self.row, self.ref, self.weights = predict, row, ref, weights
        self.cache = {}
        self.rows = 0

    def evaluate(self, masks):
        missing = sorted(set(masks) - self.cache.keys())
        if not missing:
            return
        flags = np.asarray(missing)[:, None] & (1 << np.arange(len(FIELDS))) != 0
        rows = np.where(flags[:, None, :], self.row, self.ref[None, :, :])
        scores = self.predict(with_burden(rows).reshape(-1, len(FIELDS)))
        values = logit(np.clip(scores, 1e-7, 1 - 1e-7)).reshape(len(missing), len(self.ref)) @ self.weights
        self.cache.update(zip(missing, map(float, values), strict=True))
        self.rows += len(scores)


def band(probability, cutoff):
    return "high" if probability >= min(1, cutoff * 3) else "watch" if probability >= cutoff else "low"


def driver_analysis(row, active, reference=None, include_features=True):
    start = perf_counter()
    predict, cutoff, ref, weights, _, _ = active
    if reference is not None:
        ref, weights = reference
    game = Game(predict, row, ref, weights)
    masks = [masks_for_groups(mask) for mask in range(MAX_GROUP + 1)]
    game.evaluate(masks)
    scores = [game.cache[mask] for mask in masks]
    size = len(GROUPS)
    effects = [
        sum((scores[mask | (1 << i)] - scores[mask]) / (size * comb(size - 1, mask.bit_count()))
            for mask in range(MAX_GROUP + 1) if not mask & (1 << i))
        for i in range(size)
    ]
    positive = sum(max(effect, 0) for effect in effects)
    tau = positive * .10
    groups = []
    for i, name in enumerate(GROUPS):
        after = scores[MAX_GROUP ^ (1 << i)]
        drop = scores[-1] - after
        groups.append(dict(name=name, log_odds=effects[i], drop=drop, after=float(expit(after)),
                           band_after=band(expit(after), cutoff), sensitive=name == "Profile",
                           share=max(effects[i], 0) / positive if positive else 0,
                           confirmed=bool(effects[i] > 0 and drop >= tau and drop > 0)))
    ranked = sorted(groups, key=lambda group: -group["log_odds"])
    selected = next((group for group in ranked if not group["sensitive"] and group["log_odds"] > 0), None)
    features = []
    if include_features and selected is not None:
        group_index = list(GROUPS).index(selected["name"])
        fields = [i for i in GROUPS[selected["name"]] if i != DERIVED]
        outer_masks = [(mask, masks[mask]) for mask in range(MAX_GROUP + 1) if not mask & (1 << group_index)]
        inner_masks = [(mask, sum(1 << fields[pos] for pos in range(len(fields)) if mask & (1 << pos)))
                       for mask in range(1 << len(fields))]
        game.evaluate([outer | inner for _, outer in outer_masks for _, inner in inner_masks])
        for j, idx in enumerate(fields):
            value = sum(
                (game.cache[outer | inner | (1 << idx)] - game.cache[outer | inner])
                / (size * comb(size - 1, outer_idx.bit_count())
                   * len(fields) * comb(len(fields) - 1, inner_idx.bit_count()))
                for outer_idx, outer in outer_masks for inner_idx, inner in inner_masks if not inner_idx & (1 << j)
            )
            features.append(dict(field=FIELDS[idx], log_odds=value))
        game.evaluate([ALL_FIELDS ^ (1 << idx) for idx in fields])
        for term, idx in zip(features, fields, strict=True):
            term["drop"] = scores[-1] - game.cache[ALL_FIELDS ^ (1 << idx)]
            term["confirmed"] = term["log_odds"] > 0 and term["drop"] >= tau and term["drop"] > 0
        features.sort(key=lambda term: -term["log_odds"])
    return dict(groups=ranked, features=features, threshold=tau, baseline=float(expit(scores[0])),
                probability=float(expit(scores[-1])), band=band(expit(scores[-1]), cutoff),
                top_group=selected["name"] if selected else None, rows=game.rows, elapsed_ms=(perf_counter() - start) * 1000,
                actions=[ACTIONS[group["name"]] for group in ranked if group["confirmed"] and group["name"] in ACTIONS][:3])


def recourse(row, active):
    predict, cutoff, *_ = active
    pairs = {(int(row[13]), int(row[14]))}
    for amount in (max(25000, round(row[13] * .8)), max(25000, round(row[13] * .6)), 25000):
        pairs.add((amount, int(row[14])))
        pairs.add((amount, 60))
    for tenure in (24, 36, 48, 60):
        if tenure > row[14]:
            pairs.add((int(row[13]), tenure))
    pairs.remove((int(row[13]), int(row[14])))
    pairs = sorted(pairs, key=lambda t: (
        int(t[0] != row[13]) + int(t[1] != row[14]), abs(t[0] - row[13]) / row[13] + abs(t[1] - row[14]) / 60, t))
    rows = np.repeat(row[None], len(pairs), axis=0)
    if pairs:
        rows[:, 13:15] = pairs
    probabilities = predict(with_burden(rows)) if pairs else []
    scenarios = [dict(amount=a, months=m, probability=float(p), below_cutoff=bool(p < cutoff))
                 for (a, m), p in zip(pairs, probabilities, strict=True)]
    fix = next((i for i, scenario in enumerate(scenarios) if scenario["below_cutoff"]), None)
    if fix is not None:
        rng = np.random.default_rng(17)
        perturbed = np.tile(rows[fix], (5, 1))
        perturbed[:, [6, 9, 13]] *= rng.uniform(.98, 1.02, size=(5, 3))
        perturbed[:, 6] = np.clip(perturbed[:, 6], 1, 300000)
        perturbed[:, 9] = np.clip(perturbed[:, 9], 0, 1000000)
        perturbed[:, 13] = np.clip(perturbed[:, 13], 25000, 1000000)
        scenarios[fix]["robustness"] = int((predict(with_burden(perturbed)) < cutoff).sum())
    return scenarios, len(rows) + (5 if fix is not None else 0)


def assess(row, active, inputs, fixture, progress):
    result = score_application(row, active, progress)
    progress("Testing reasons and repayment scenarios")
    result["review"] = driver_analysis(row, active)
    result["rows"] += result["review"]["rows"]
    findings = evidence_findings(inputs, fixture)
    for item in findings:
        changed = application_row(dict(inputs, **{item["field"]: item["correction"]}))
        probability = float(active[0]([changed])[0])
        item.update(probability=probability, below_cutoff=probability < active[1],
                    changes_recommendation=(probability >= active[1]) != result["denied"])
    result["findings"] = findings
    result["rows"] += len(findings)
    result["scenarios"], scenario_rows = recourse(row, active) if result["denied"] else ([], 0)
    result["rows"] += scenario_rows
    return result


def risk_reference(active, alternate=False):
    predict, *_ = active
    pool = generate()[0][55000:]
    scores = predict(pool)
    candidates = pool[np.argsort(scores, kind="stable")[:len(pool) // 4]]
    if alternate:
        candidates = candidates[np.random.default_rng(8).permutation(len(candidates))]
    return representative_records(candidates)


def _quality(active, rows, labels):
    predict, cutoff, *_ = active
    scores = predict(rows)
    order = np.argsort(scores)
    n = len(labels)
    bands = dict(low=scores < cutoff, watch=(scores >= cutoff) & (scores < 3 * cutoff), high=scores >= 3 * cutoff)

    def summary(part):
        return dict(n=len(part), predicted=float(scores[part].mean()) if len(part) else None,
                    observed=float(labels[part].mean()) if len(part) else None)

    return dict(n=n, auc=float(roc_auc_score(labels, scores)), brier=float(brier_score_loss(labels, scores)),
                default_rate=float(labels.mean()), cutoff=cutoff,
                bands={key: summary(np.flatnonzero(mask)) for key, mask in bands.items()},
                deciles=[summary(part) for part in np.array_split(order, 10)]), scores


@lru_cache(maxsize=1)
def synthetic_holdout():
    x, y, _ = generate()
    return x[40000:50000], y[40000:50000]


def risk_book(active, band_name, limit, offset):
    rows, labels = synthetic_holdout()
    probabilities = active[0](rows)
    choices = sorted((i for i, probability in enumerate(probabilities) if band(probability, active[1]) == band_name),
                     key=lambda i: (-probabilities[i], i))
    return {"version": active[-1], "total": len(choices), "items": [
        dict(id=int(i), name=f"SB-{i + 1:05d}", probability=float(probabilities[i]),
             label="Defaulted" if labels[i] else "Repaid")
        for i in choices[offset:offset + limit]
    ]}


def risk_case(active, reference, index):
    rows, labels = synthetic_holdout()
    review = driver_analysis(rows[index], active, reference)
    for group in review["groups"]:
        if group["sensitive"]:
            group.pop("log_odds")
            for key in ("drop", "after", "band_after", "share", "confirmed"):
                group.pop(key)
    return {**review, "outcome": "Defaulted" if labels[index] else "Repaid", "version": active[-1]}


def attribution_benchmark(row, active, probability, repetitions=5):
    predict, _, ref, weights, _, _ = active
    first = {}
    stable = {"shap": True, "lime": True}
    rows = {"shap": [], "lime": []}
    times = {"shap": [], "lime": []}
    for seed in range(17, 17 + repetitions):
        shap, lime = explain(predict, row, ref, weights, EXCLUDED, LIMITS, probability, seed=seed)
        for method, result in (("shap", shap), ("lime", lime)):
            ordered = tuple(term["field"] for term in result["terms"][:3])
            if seed == 17:
                first[method] = ordered
            else:
                stable[method] &= ordered == first[method]
            rows[method].append(result["rows"])
            times[method].append(result["elapsed_ms"])
    return stable, rows, times


@lru_cache(maxsize=1)
def fit_challenger():
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    x, y, _ = generate()
    model = make_pipeline(StandardScaler(), LogisticRegression()).fit(x[:40000], y[:40000])
    calibrated = model.predict_proba(x[50000:55000])[:, 1]
    cutoff = float(np.quantile(calibrated, .55))
    scaler, regression = (step for _, step in model.steps)
    version = hashlib.sha256(np.concatenate([
        scaler.mean_, scaler.scale_, regression.coef_.ravel(), regression.intercept_, [cutoff],
    ]).astype("<f8").tobytes()).hexdigest()
    return model, cutoff, version


def compare_application(row, active):
    model, cutoff, version = fit_challenger()
    stack_probability = float(active[0]([row])[0])
    challenger_probability = float(model.predict_proba([row])[0, 1])
    return {
        "stack": dict(name="Credit stack", version=active[-1], probability=stack_probability,
                      cutoff=active[1], below_cutoff=stack_probability < active[1]),
        "challenger": dict(name="Logistic benchmark", version=version, probability=challenger_probability,
                           cutoff=cutoff, below_cutoff=challenger_probability < cutoff),
        "agree": (stack_probability < active[1]) == (challenger_probability < cutoff),
    }


def portfolio(active, profile_count=30):
    x, y, flags = generate()
    test = x[40000:50000]
    labels = y[40000:50000]
    result, probabilities = _quality(active, test, labels)
    ref = risk_reference(active)
    alt_ref = risk_reference(active, alternate=True)
    rng = np.random.default_rng(42)
    indices = np.flatnonzero(probabilities >= active[1])
    sample = rng.choice(indices, min(profile_count, len(indices)), replace=False)
    tests, agreement, runtimes, rows, stability = [], [], [], [], []
    method_stability = {"shap": [], "lime": []}
    method_rows = {"shap": [], "lime": []}
    method_times = {"shap": [], "lime": []}
    benchmark_n = min(12, len(sample))
    for position, idx in enumerate(sample):
        row = test[idx]
        findings = score_application(row, active)
        risk = driver_analysis(row, active, ref, include_features=False)
        alternate = driver_analysis(row, active, alt_ref, include_features=False)
        top = next((g for g in risk["groups"] if g["name"] == risk["top_group"]), None)
        tests.append(bool(top and top["confirmed"]))
        stability.append(risk["top_group"] == alternate["top_group"])
        overlap = findings["agreement"]
        agreement.append(len(overlap["shared"]))
        runtimes.append(risk["elapsed_ms"])
        rows.append(risk["rows"])
        if position < benchmark_n:
            stable, counts, elapsed = attribution_benchmark(row, active, float(probabilities[idx]))
            for method in method_stability:
                method_stability[method].append(stable[method])
                method_rows[method].extend(counts[method])
                method_times[method].extend(elapsed[method])

    challenger, challenger_cut, challenger_version = fit_challenger()
    challenger_scores = challenger.predict_proba(test)[:, 1]
    result["challenger"] = dict(name="Logistic benchmark", version=challenger_version,
                                auc=float(roc_auc_score(labels, challenger_scores)),
                                cutoff=challenger_cut, approval=float((challenger_scores < challenger_cut).mean()),
                                disagreement=float(((challenger_scores >= challenger_cut) != (probabilities >= active[1])).mean()),
                                stack_approval=float((probabilities < active[1]).mean()))
    result["explanations"] = dict(n=len(sample), top_confirmed=float(np.mean(tests)), top_stable=float(np.mean(stability)),
                                   overlap_mean=float(np.mean(agreement)), rows_p50=float(np.median(rows)),
                                   rows_p95=float(np.percentile(rows, 95)), ms_p50=float(np.median(runtimes)),
                                   ms_p95=float(np.percentile(runtimes, 95)))
    result["benchmark"] = {
        "n": benchmark_n, "runs_per_record": 5,
        **{method: dict(stability=float(np.mean(method_stability[method])) if benchmark_n else None,
                        rows_p50=float(np.median(method_rows[method])) if benchmark_n else None,
                        elapsed_ms_p50=float(np.median(method_times[method])) if benchmark_n else None)
           for method in method_stability},
    }
    # No source statement joins in the generator: measure flags on the known held-out DPD labels.
    planted = flags["stale"][40000:50000]
    suggested = test[:, 1] == 75
    tp = int(np.count_nonzero(planted & suggested))
    fp = int(np.count_nonzero(~planted & suggested))
    fn = int(np.count_nonzero(planted & ~suggested))
    result["detector_screen"] = dict(n=len(test), tp=tp, fp=fp, fn=fn, precision=tp / (tp + fp) if tp + fp else None,
                                      recall=tp / (tp + fn) if tp + fn else None)
    orders = []
    for idx in rng.choice(len(test), 400, replace=False):
        inputs = {field: float(test[idx, i]) for i, field in enumerate(FIELDS)}
        orders.append(offers_for(inputs, "business" if inputs["occupation"] in (2, 3) else "other",
                                 int(idx % 9) * 50000, True, audit=True))
    flagged = [item["extra_cost_inr"] for item in orders if item["steering_flag"] and item["extra_cost_inr"] is not None]
    result["offer_audit"] = dict(n=len(orders), flagged=len(flagged),
                                 flips=sum(item["flip_test"]["top_changed"] for item in orders),
                                 median_extra=float(np.median(flagged)) if flagged else 0)
    return result
