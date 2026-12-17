"""Why: exact group Shapley and Owen values against a contrastive reference (BLUEPRINT §4.2, P6).

Reference: the approved applicants nearest the cut-off (closest 10% of approvals), reduced to 20 weighted
k-medoids. v(S) = weighted mean over medoids of the model's log-odds with x's values on S and the
medoid's elsewhere (interventional; FOIR is a player in 'loan_ask' and is not re-derived inside coalitions).
Level 1: the 5 groups are players, 2^5 coalitions -> exact group Shapley.
Level 2: exact Owen values for the features of the top 2 groups, reusing level-1 coalitions.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from itertools import combinations
from math import factorial

import numpy as np

from .schema import load_schema

REFERENCE_NAME = "approved applicants nearest the cut-off"


# ---------------------------------------------------------------- reference
@dataclass
class Reference:
    medoids: np.ndarray          # (k, 19) encoded rows
    weights: np.ndarray          # (k,) cluster sizes
    pool_size: int               # rows in the near-cut-off approval set
    seed: int
    threshold: float
    name: str = REFERENCE_NAME
    members: np.ndarray | None = field(default=None, repr=False)  # the near-cut-off rows themselves

    def info(self) -> dict:
        return {"name": self.name, "pool_size": int(self.pool_size), "n_medoids": int(len(self.medoids)),
                "seed": int(self.seed)}


def _feature_kinds():
    s = load_schema()
    return np.array([f["type"] == "categorical" for f in s.features])


def mixed_distance(A: np.ndarray, B: np.ndarray, scale: np.ndarray) -> np.ndarray:
    """Gower-style distance: |a-b|/scale on numeric/ordinal columns, mismatch (0/1) on categoricals."""
    cat = _feature_kinds()
    A = np.atleast_2d(A)
    B = np.atleast_2d(B)
    num = np.abs(A[:, None, ~cat] - B[None, :, ~cat]) / scale[~cat]
    mis = (A[:, None, cat] != B[None, :, cat]).astype(float)
    return (num.sum(-1) + mis.sum(-1)) / A.shape[1]


def column_scale(X: np.ndarray) -> np.ndarray:
    sd = X.std(axis=0)
    sd[sd == 0] = 1.0
    return sd


def kmedoids(X: np.ndarray, k: int, seed: int, scale: np.ndarray, max_iter: int = 100):
    """Alternating k-medoids with k-means++ seeding. Returns (medoid indices, labels)."""
    rng = np.random.default_rng(seed)
    D = mixed_distance(X, X, scale)
    n = len(X)
    k = min(k, n)
    centers = [int(rng.integers(n))]
    for _ in range(1, k):
        d2 = D[:, centers].min(axis=1) ** 2
        p = d2 / d2.sum() if d2.sum() > 0 else np.full(n, 1 / n)
        centers.append(int(rng.choice(n, p=p)))
    centers = np.array(centers)
    for _ in range(max_iter):
        labels = D[:, centers].argmin(axis=1)
        new = centers.copy()
        for c in range(k):
            members = np.where(labels == c)[0]
            if len(members):
                new[c] = members[D[np.ix_(members, members)].sum(axis=1).argmin()]
        if np.array_equal(new, centers):
            break
        centers = new
    labels = D[:, centers].argmin(axis=1)
    return centers, labels


def build_reference(pool: np.ndarray, pool_scores: np.ndarray, threshold: float, n_medoids: int = 20,
                    seed: int = 7, frac: float = 0.10) -> Reference:
    """Near-cut-off approvals (closest `frac` of approvals by score) -> weighted k-medoids."""
    approved = np.where(pool_scores < threshold)[0]
    n_near = max(n_medoids, int(round(frac * len(approved))))
    near = approved[np.argsort(pool_scores[approved])[::-1][:n_near]]  # highest scores below the cut-off
    Xn = pool[near]
    centers, labels = kmedoids(Xn, n_medoids, seed, column_scale(pool))
    weights = np.bincount(labels, minlength=len(centers)).astype(float)
    return Reference(medoids=Xn[centers].copy(), weights=weights, pool_size=len(near), seed=seed,
                     threshold=float(threshold), members=Xn)


# ---------------------------------------------------------------- attribution
@dataclass
class Attribution:
    group_values: dict[str, float]
    v_empty: float
    v_full: float
    sum_positive: float
    top_groups: list[str]
    owen: dict[str, float]               # features of the top groups -> Owen value (log-odds)
    shares: dict[str, float]             # owen / sum_positive
    loo: dict[str, float]                # leave-one-out v(N) - v(N \ i) for the owen features
    rows: dict[str, int]
    reference: dict
    rerun_top_group: str | None = None
    rerun_agrees: bool | None = None


class _Game:
    """Memoised coalition values v(mask) for one applicant x against one reference."""

    def __init__(self, sock, x, ref: Reference, decision_id: str):
        self.sock, self.x, self.ref, self.decision_id = sock, np.asarray(x, float), ref, decision_id
        self.v: dict[bytes, float] = {}

    @staticmethod
    def key(mask) -> bytes:
        return np.asarray(mask, dtype=bool).tobytes()

    def ensure(self, masks, step: str):
        masks = [np.asarray(m, bool) for m in masks]
        todo, seen = [], set()
        for m in masks:
            k = self.key(m)
            if k not in self.v and k not in seen:
                seen.add(k)
                todo.append(m)
        if not todo:
            return
        k_med = len(self.ref.medoids)
        rows = np.repeat(self.ref.medoids[None, :, :], len(todo), axis=0)  # (M, k, 19)
        for i, m in enumerate(todo):
            rows[i][:, m] = self.x[m]
        z = self.sock.score(rows.reshape(-1, rows.shape[-1]), step=step, decision_id=self.decision_id)
        z = z.reshape(len(todo), k_med)
        vals = z @ self.ref.weights / self.ref.weights.sum()
        for m, v in zip(todo, vals):
            self.v[self.key(m)] = float(v)

    def __call__(self, mask) -> float:
        return self.v[self.key(mask)]


def _mask(idx_lists, n=19):
    m = np.zeros(n, bool)
    for idx in idx_lists:
        m[list(idx)] = True
    return m


def _shapley_weight(size: int, n: int) -> float:
    return factorial(size) * factorial(n - size - 1) / factorial(n)


def group_shapley(game: _Game, group_idx: dict[str, list[int]], step: str) -> tuple[dict[str, float], float, float]:
    names = list(group_idx)
    n = len(names)
    subsets = [c for r in range(n + 1) for c in combinations(range(n), r)]
    masks = {c: _mask([group_idx[names[i]] for i in c]) for c in subsets}
    game.ensure(masks.values(), step)
    phi = {}
    for i, g in enumerate(names):
        tot = 0.0
        others = [j for j in range(n) if j != i]
        for r in range(n):
            for c in combinations(others, r):
                with_i = tuple(sorted(c + (i,)))
                tot += _shapley_weight(r, n) * (game(masks[with_i]) - game(masks[c]))
        phi[g] = tot
    return phi, game(masks[()]), game(masks[tuple(range(n))])


def owen_values(game: _Game, group_idx: dict[str, list[int]], target: str, step: str) -> dict[int, float]:
    """Exact Owen values for the features of group `target` (unions = the schema groups)."""
    names = list(group_idx)
    m = len(names)
    others = [g for g in names if g != target]
    feats = group_idx[target]
    nk = len(feats)
    masks = []
    plan = []
    for r in range(len(others) + 1):
        for R in combinations(others, r):
            base = [group_idx[g] for g in R]
            wr = _shapley_weight(r, m)
            for t in range(nk + 1):
                for T in combinations(feats, t):
                    masks.append(_mask(base + [list(T)]))
            plan.append((base, wr))
    game.ensure(masks, step)
    phi = {}
    for i in feats:
        rest = [f for f in feats if f != i]
        tot = 0.0
        for base, wr in plan:
            for t in range(nk):
                wt = _shapley_weight(t, nk)
                for T in combinations(rest, t):
                    tot += wr * wt * (game(_mask(base + [list(T) + [i]])) - game(_mask(base + [list(T)])))
        phi[i] = tot
    return phi


def attribute(sock, x, ref: Reference, decision_id: str, rerun_reference: Reference | None = None,
              n_top_groups: int = 2) -> Attribution:
    s = load_schema()
    names = s.input_names
    group_idx = {g: [names.index(f) for f in fs] for g, fs in s.groups.items()}
    game = _Game(sock, x, ref, decision_id)
    gv, v0, vN = group_shapley(game, group_idx, "level1")
    sum_pos = sum(v for v in gv.values() if v > 0)
    top = sorted(gv, key=lambda g: gv[g], reverse=True)[:n_top_groups]
    owen = {}
    for g in top:
        for i, v in owen_values(game, group_idx, g, "owen").items():
            owen[names[i]] = v
    full = np.ones(19, bool)
    loo = {}
    for f in owen:
        m = full.copy()
        m[names.index(f)] = False
        game.ensure([m], "owen")  # already computed inside the Owen table
        loo[f] = vN - game(m)
    shares = {f: (v / sum_pos if sum_pos > 0 else 0.0) for f, v in owen.items()}
    a = Attribution(group_values=gv, v_empty=v0, v_full=vN, sum_positive=sum_pos, top_groups=top, owen=owen,
                    shares=shares, loo=loo, rows={}, reference=ref.info())
    if rerun_reference is not None:
        g2, _, _ = group_shapley(_Game(sock, x, rerun_reference, decision_id), group_idx, "level1")
        a.rerun_top_group = max(g2, key=g2.get)
        a.rerun_agrees = a.rerun_top_group == top[0]
    a.rows = sock.rows(decision_id)
    return a
