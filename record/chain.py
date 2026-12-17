"""The shared record: an append-only, hash-linked log that every flow writes to (SCOPE §5).

Each line of the JSONL file is {seq, ts, prev_hash, body, hash}, where
hash = sha256(prev_hash + canonical_json(body) + seq + ts). Changing any byte of an earlier record breaks
verification at that record. Body fields: flow, model_version_hash, inputs, outputs, tests (flow-specific).
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

GENESIS = "0" * 64


def _default(o):
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, (np.bool_,)):
        return bool(o)
    raise TypeError(type(o))


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=_default)


def _hash(prev: str, seq: int, ts: str, body: dict) -> str:
    return hashlib.sha256(f"{prev}|{seq}|{ts}|{canonical_json(body)}".encode("utf-8")).hexdigest()


class RecordChain:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def read_all(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(l) for l in self.path.read_text(encoding="utf-8").splitlines() if l.strip()]

    def append(self, body: dict, ts: str | None = None) -> dict:
        recs = self.read_all()
        prev = recs[-1]["hash"] if recs else GENESIS
        seq = len(recs)
        ts = ts or datetime.now(timezone.utc).isoformat(timespec="seconds")
        body = json.loads(canonical_json(body))  # normalise numpy types
        rec = {"seq": seq, "ts": ts, "prev_hash": prev, "body": body, "hash": _hash(prev, seq, ts, body)}
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(canonical_json(rec) + "\n")
        return rec

    def verify(self) -> tuple[bool, int | None]:
        """(True, None) if the chain is intact, else (False, seq of the first bad record)."""
        prev = GENESIS
        for i, r in enumerate(self.read_all()):
            if r["seq"] != i or r["prev_hash"] != prev or _hash(prev, r["seq"], r["ts"], r["body"]) != r["hash"]:
                return False, i
            prev = r["hash"]
        return True, None

    def find(self, key: str, value) -> list[dict]:
        return [r for r in self.read_all() if r["body"].get(key) == value]


# ---------------------------------------------------------------- Loans
def loans_entry(decision: dict, x) -> dict:
    """Record body for one explained Loans decision (inputs are the encoded 19-value row)."""
    x = [float(v) for v in np.asarray(x, dtype=np.float64)]
    return {
        "flow": "loans",
        "decision_id": decision["decision_id"],
        "applicant_id": decision["applicant_id"],
        "model_version_hash": decision["model"]["version_hash"],
        "input_hash": hashlib.sha256(canonical_json(x).encode()).hexdigest(),
        "inputs": x,
        "outputs": {"outcome": decision["outcome"], "score_logodds": decision["score_logodds"],
                    "threshold_logodds": decision["threshold_logodds"]},
        "tests": {"reasons": decision["reasons"], "sensitive_routed": decision["sensitive_routed"],
                  "sufficiency": decision["sufficiency"], "error_suspects": decision["error_suspects"],
                  "fix": decision["fix"], "reference": decision["reference"]},
        "rows_by_step": decision["rows_by_step"],
    }


def replay_loans(record: dict, adapter, tol: float = 1e-6) -> dict:
    """Re-score the stored inputs against the recorded model version and compare the output."""
    from loans.core.counted import logit

    body = record["body"]
    if adapter.version_hash != body["model_version_hash"]:
        return {"matches": False, "reason": "model version differs from the recorded one"}
    z = float(logit(adapter.predict_proba(np.asarray([body["inputs"]], dtype=np.float64)))[0])
    ok = abs(z - body["outputs"]["score_logodds"]) <= tol
    return {"matches": bool(ok), "score_logodds": z, "recorded": body["outputs"]["score_logodds"]}
