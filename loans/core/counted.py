"""The counted socket: every Loans engine model call goes through CountedSocket.score.

- returns log-odds of default (probabilities only at the edges);
- counts rows actually sent to the model, per decision and per step;
- caches identical rows (per model version), so repeats cost 0 rows;
- logs every batch.
"""
from __future__ import annotations

import time
from collections import defaultdict

import numpy as np

STEPS = ("level1", "owen", "gate", "errors", "fix", "proxy", "replay", "other")
EPS = 1e-9


def logit(p):
    p = np.clip(np.asarray(p, dtype=np.float64), EPS, 1 - EPS)
    return np.log(p) - np.log1p(-p)


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.asarray(z, dtype=np.float64)))


class CountedSocket:
    def __init__(self, adapter, cache: bool = True):
        self.adapter = adapter
        self.cache_on = cache
        self._cache: dict[bytes, float] = {}
        self._rows: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
        self.log: list[dict] = []

    @property
    def version_hash(self) -> str:
        return self.adapter.version_hash

    def score(self, X, step: str = "other", decision_id: str = "-") -> np.ndarray:
        """Log-odds of default for each row of X (n, 19)."""
        X = np.ascontiguousarray(np.atleast_2d(np.asarray(X, dtype=np.float64)))
        keys = [x.astype(np.float32).tobytes() for x in X]  # float32: what the model sees
        out = np.empty(len(X), dtype=np.float64)
        todo: dict[bytes, list[int]] = {}
        for i, k in enumerate(keys):
            if self.cache_on and k in self._cache:
                out[i] = self._cache[k]
            elif self.cache_on:
                todo.setdefault(k, []).append(i)
            else:  # no cache: every row is sent, so counts equal the design arithmetic
                todo[k + i.to_bytes(4, "little")] = [i]
        t0 = time.perf_counter()
        if todo:
            first = [idx[0] for idx in todo.values()]
            z = logit(self.adapter.predict_proba(X[first]))
            for (k, idx), v in zip(todo.items(), z):
                out[idx] = v
                if self.cache_on:
                    self._cache[k] = float(v)
        sent = len(todo)
        self._rows[decision_id][step] += sent
        self.log.append({"decision_id": decision_id, "step": step, "rows_requested": len(X),
                         "rows_sent": sent, "ms": round(1000 * (time.perf_counter() - t0), 3)})
        return out

    def rows(self, decision_id: str) -> dict[str, int]:
        return {k: v for k, v in self._rows.get(decision_id, {}).items() if v}

    def total_rows(self, decision_id: str) -> int:
        return sum(self.rows(decision_id).values())
