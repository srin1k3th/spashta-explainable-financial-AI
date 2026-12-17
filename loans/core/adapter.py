"""Model adapters: the only way any engine reaches a Loans model.

Every adapter exposes predict_proba(X) -> p_default (n,) on float arrays (n, 19) in schema order,
plus version_hash. The engine never calls these directly; it goes through CountedSocket.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Callable

import numpy as np

from .schema import load_schema

MAX_ROWS_PER_POST = 5000
DEFAULT_MODEL_DIR = Path(__file__).resolve().parents[1] / "data" / "out"


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


class Adapter:
    version_hash: str = ""

    @property
    def schema(self):
        return load_schema()

    def predict_proba(self, X: np.ndarray) -> np.ndarray:  # pragma: no cover - interface
        raise NotImplementedError


class OnnxAdapter(Adapter):
    """In-process ONNX Runtime. Expects a binary classifier exported with zipmap disabled."""

    def __init__(self, path):
        import onnxruntime as ort

        self.path = Path(path)
        self.session = ort.InferenceSession(str(self.path), providers=["CPUExecutionProvider"])
        self.input_name = self.session.get_inputs()[0].name
        outs = self.session.get_outputs()
        self.prob_output = outs[1].name if len(outs) > 1 else outs[0].name
        self.version_hash = file_sha256(self.path)

    def predict_proba(self, X):
        X = np.asarray(X, dtype=np.float32)
        out = self.session.run([self.prob_output], {self.input_name: X})[0]
        if isinstance(out, list):  # zipmap left on: list of {label: prob}
            return np.array([r[1] for r in out], dtype=np.float64)
        out = np.asarray(out, dtype=np.float64)
        return out[:, 1] if out.ndim == 2 else out


class JoblibAdapter(Adapter):
    """In-process scikit-learn model saved with joblib (fallback if ONNX export fails)."""

    def __init__(self, path):
        import joblib

        self.path = Path(path)
        self.model = joblib.load(self.path)
        self.version_hash = file_sha256(self.path)

    def predict_proba(self, X):
        # float32 first, so joblib and ONNX see identical inputs
        X = np.asarray(X, dtype=np.float32).astype(np.float64)
        return np.asarray(self.model.predict_proba(X)[:, 1], dtype=np.float64)


class CallableAdapter(Adapter):
    """Wrap any function X -> p (stubs, and log-odds wrappers such as M3)."""

    def __init__(self, fn: Callable[[np.ndarray], np.ndarray], version_hash: str):
        self.fn = fn
        self.version_hash = version_hash

    def predict_proba(self, X):
        return np.asarray(self.fn(np.asarray(X, dtype=np.float64)), dtype=np.float64)


class HttpAdapter(Adapter):
    """HTTP batch adapter: POST {base}/predict_proba with {"rows": [[...19 floats], ...]} -> {"p": [...]}.

    Batches above MAX_ROWS_PER_POST are split. `client` may be any httpx-compatible client
    (a FastAPI TestClient in tests).
    """

    def __init__(self, base_url: str, client=None, max_rows: int = MAX_ROWS_PER_POST, timeout: float = 60.0):
        import httpx

        self.base_url = base_url.rstrip("/")
        self.client = client or httpx.Client(timeout=timeout)
        self.max_rows = max_rows
        self.posts = 0
        r = self.client.get(f"{self.base_url}/version")
        r.raise_for_status()
        self.version_hash = r.json()["version_hash"]

    def predict_proba(self, X):
        X = np.asarray(X, dtype=np.float64)
        parts = []
        for i in range(0, len(X), self.max_rows):
            chunk = X[i:i + self.max_rows]
            r = self.client.post(f"{self.base_url}/predict_proba", json={"rows": chunk.tolist()})
            r.raise_for_status()
            self.posts += 1
            parts.append(np.asarray(r.json()["p"], dtype=np.float64))
        return np.concatenate(parts) if parts else np.empty(0)


def load_m1(model_dir=None):
    """Load M1 from L-data's output folder: m1.onnx if present, else m1.joblib. Returns (adapter, meta)."""
    d = Path(model_dir) if model_dir else DEFAULT_MODEL_DIR
    meta_path = d / "m1_meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    if (d / "m1.onnx").exists():
        return OnnxAdapter(d / "m1.onnx"), meta
    if (d / "m1.joblib").exists():
        return JoblibAdapter(d / "m1.joblib"), meta
    raise FileNotFoundError(f"no m1.onnx or m1.joblib in {d}")
