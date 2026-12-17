"""The Loans engine entry point: one call -> a contract decision object (L-core's fields).

L-err fills error_suspects, correction_packet and fix on the returned dict afterwards.

    eng = Engine.from_m1()                       # loads M1, the reference pool and the threshold
    d = eng.explain_applicant(applicant_dict)    # or eng.explain(encoded_row, applicant_id=...)
"""
from __future__ import annotations

import itertools
import time

import numpy as np

from .attribution import attribute, build_reference
from .contract import CONTRACT_VERSION
from .counted import CountedSocket, sigmoid
from .features import encode, to_model_row
from .gate import run_gate
from .schema import load_schema

_ids = itertools.count(1)


class Engine:
    def __init__(self, sock: CountedSocket, pool: np.ndarray, threshold_logodds: float, model_name="M1",
                 model_label="Bank X", seed: int = 7, rerun: bool = True):
        self.sock = sock
        self.pool = np.asarray(pool, dtype=np.float64)
        self.threshold = float(threshold_logodds)
        self.model_name, self.model_label = model_name, model_label
        z = sock.score(self.pool, step="other", decision_id="setup")
        self.reference = build_reference(self.pool, z, self.threshold, n_medoids=20, seed=seed)
        self.reference2 = build_reference(self.pool, z, self.threshold, n_medoids=20, seed=seed + 1) if rerun else None

    @classmethod
    def from_m1(cls, model_dir=None, seed: int = 7):
        """M1 + the reference-pool split + the threshold, from L-data's outputs."""
        from loans.data.api import load_split  # L-data's loader (contract §2)

        from .adapter import load_m1

        adapter, meta = load_m1(model_dir)
        pool = encode(load_split("refpool"))
        return cls(CountedSocket(adapter), pool, meta["threshold_logodds"], seed=seed)

    def score(self, x) -> float:
        return float(self.sock.score(np.asarray(x, float)[None, :], step="other", decision_id="score")[0])

    def explain_applicant(self, applicant: dict, decision_id: str | None = None) -> dict:
        x = encode([to_model_row(applicant)])[0]
        return self.explain(x, applicant_id=applicant["applicant_id"], decision_id=decision_id)

    def explain(self, x, applicant_id: str, decision_id: str | None = None) -> dict:
        s = load_schema()
        x = np.asarray(x, dtype=np.float64)
        did = decision_id or f"D-{applicant_id}-{next(_ids)}"
        t0 = time.perf_counter()
        a = attribute(self.sock, x, self.reference, did, rerun_reference=self.reference2)
        score = a.v_full
        denied = score >= self.threshold
        gate = run_gate(self.sock, x, a, self.reference, self.pool, self.threshold, did) if denied else None
        flags = list(gate.flags) if gate else []
        if a.rerun_agrees is False:
            flags.append("top_reason_unstable_across_reference_draws")
        return {
            "contract_version": CONTRACT_VERSION,
            "decision_id": did,
            "applicant_id": applicant_id,
            "synthetic_applicant": True,
            "mock": False,
            "model": {"name": self.model_name, "label": self.model_label, "version_hash": self.sock.version_hash},
            "threshold_logodds": self.threshold,
            "score_logodds": score,
            "prob_default": float(sigmoid(score)),
            "outcome": "denied" if denied else "approved",
            "margin_logodds": score - self.threshold,
            "reference": a.reference,
            "group_values": a.group_values,
            "sum_positive": a.sum_positive,
            "reasons": gate.reasons if gate else [],
            "sensitive_routed": gate.sensitive_routed if gate else [],
            "sufficiency": gate.sufficiency if gate else None,
            "error_suspects": [],
            "correction_packet": None,
            "fix": None,
            "flags": flags,
            "rows_by_step": self.sock.rows(did),
            "record_hash": None,
            "officer": {
                "owen": a.owen, "loo": a.loo, "top_groups": a.top_groups, "v_empty": a.v_empty,
                "rerun_top_group": a.rerun_top_group, "rerun_agrees": a.rerun_agrees,
                "deletions": gate.deletions if gate else None, "tau": gate.tau if gate else None,
                "seconds": round(time.perf_counter() - t0, 3),
                "feature_values": dict(zip(s.input_names, map(float, x))),
            },
        }
