"""Serve any adapter over HTTP for HttpAdapter (also how C serves M4 for the blind test).

Run:  python -m loans.core.http_server --model loans/data/out/m1.onnx --port 8101
"""
from __future__ import annotations

import argparse

import numpy as np
from fastapi import FastAPI
from pydantic import BaseModel


class Rows(BaseModel):
    rows: list[list[float]]


def make_app(adapter) -> FastAPI:
    app = FastAPI(title="Spashta model endpoint")

    @app.get("/version")
    def version():
        return {"version_hash": adapter.version_hash}

    @app.post("/predict_proba")
    def predict(body: Rows):
        p = adapter.predict_proba(np.asarray(body.rows, dtype=np.float64))
        return {"p": [float(v) for v in p]}

    return app


def main():
    import uvicorn

    from .adapter import JoblibAdapter, OnnxAdapter

    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--port", type=int, default=8101)
    a = ap.parse_args()
    adapter = OnnxAdapter(a.model) if a.model.endswith(".onnx") else JoblibAdapter(a.model)
    uvicorn.run(make_app(adapter), host="127.0.0.1", port=a.port)


if __name__ == "__main__":
    main()
