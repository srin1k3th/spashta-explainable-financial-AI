# Spashta single-app deploy: one web process, no WebSockets, seeded synthetic data.
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 \
    SPASHTA_DB=/data/spashta.sqlite
# LightGBM and XGBoost need the OpenMP runtime.
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements-v0.txt requirements-lan.txt ./
RUN pip install --no-cache-dir -r requirements-lan.txt
COPY . .
RUN mkdir -p /data

EXPOSE 8000
CMD ["sh", "-c", "uvicorn api.lan:configured_app --factory --host 0.0.0.0 --port ${PORT:-8000} --workers 1 --proxy-headers --forwarded-allow-ips='*'"]
