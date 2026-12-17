#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
PYTHON=${PYTHON:-python3}
if [ ! -f loans/data/out/data.sqlite ]; then "$PYTHON" -m loans.data.generate; fi
if [ ! -f loans/data/out/m1.onnx ] || [ ! -f loans/data/out/m1_meta.json ]; then "$PYTHON" -m loans.data.train; fi
exec "$PYTHON" -m uvicorn app.loan_demo:app --host 127.0.0.1 --port "${PORT:-8767}"
