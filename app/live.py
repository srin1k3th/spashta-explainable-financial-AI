"""Live demo services behind the hub: explanation metrics from real runs, and the training job.

Metrics: every explanation the engine produces (loan decision, default-risk view) records its own
measured wall time, model rows and test results as a stored 'explain_metric' event. The summary is
computed from those stored events, so it survives restarts and matches what the screens showed.

Training: one job at a time, started by an analyst or auditor. The work runs in a separate process
(app/train_job.py); a daemon thread relays its per-epoch messages to the hub. Start, finish and failure
are stored events (replayed after a reconnect); each epoch is a transient update whose latest value is
in every hello snapshot.
"""
from __future__ import annotations

import multiprocessing as mp
import threading
import time

import numpy as np
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from app import security as S
from app import store
from app.hub import hub

router = APIRouter()
VIEWERS = ("officer", "analyst", "auditor", "monitor")


# ------------------------------------------------------------------ explanation metrics
def record(flow: str, ms: float, rows: int, **extra):
    """Called from worker threads after a real explanation run. No applicant id: never sent to customers."""
    store.emit("explain_metric", dict(flow=flow, ms=round(float(ms), 1), rows=int(rows), **extra))


def record_decision(d: dict):
    off = d.get("officer") or {}
    reasons = d.get("reasons") or []
    record("loan", (off.get("seconds") or 0) * 1000, sum((d.get("rows_by_step") or {}).values()),
           outcome=d.get("outcome"), reasons=len(reasons),
           confirmed=sum(1 for r in reasons if str(r.get("status", "")).startswith("confirmed")),
           stable=off.get("rerun_agrees"))


def metrics_summary() -> dict:
    evs = store.events_of(("explain_metric",), 500)
    out = {}
    for flow in sorted({e["body"]["flow"] for e in evs}):
        b = [e["body"] for e in evs if e["body"]["flow"] == flow]
        ms = np.array([x["ms"] for x in b])
        rows = np.array([x["rows"] for x in b])
        conf = [x for x in b if x.get("reasons")]
        stab = [x["stable"] for x in b if x.get("stable") is not None]
        out[flow] = dict(n=len(b), ms_p50=float(np.percentile(ms, 50)), ms_p95=float(np.percentile(ms, 95)),
                         rows_p50=float(np.percentile(rows, 50)),
                         confirmed_share=(sum(x["confirmed"] for x in conf) / max(1, sum(x["reasons"] for x in conf))) if conf else None,
                         stable_share=(sum(1 for s in stab if s) / len(stab)) if stab else None,
                         last=b[-1])
    return out


# ------------------------------------------------------------------ training job
class Job:
    def __init__(self):
        self.proc: mp.Process | None = None
        self.state: dict | None = None
        self.lock = threading.Lock()

    def running(self) -> bool:
        return self.proc is not None and self.proc.is_alive()

    def start(self, by: dict, epochs: int) -> dict:
        from app import train_job
        with self.lock:
            if self.running():
                raise HTTPException(409, "A training run is already in progress")
            ctx = mp.get_context("spawn")
            q = ctx.Queue()
            self.proc = ctx.Process(target=train_job.run, args=(q, epochs), daemon=True, name="spashta-train")
            self.proc.start()
            job_id = f"T-{int(time.time())}"
            self.state = dict(job_id=job_id, by=by["user_id"], by_name=by["name"], started=time.time(),
                              epochs=epochs, phase="starting", history=[])
            hub.live("training", self.state)
            store.emit("training", dict(job_id=job_id, phase="started", by=by["user_id"], epochs=epochs))
            threading.Thread(target=self._relay, args=(q, self.proc), daemon=True).start()
            return self.state

    def cancel(self, by: dict):
        with self.lock:
            if not self.running():
                raise HTTPException(409, "No training run in progress")
            self.proc.terminate()
        self._finish(dict(phase="cancelled", by=by["user_id"]))

    def _relay(self, q, proc):
        while True:
            try:
                m = q.get(timeout=1.0)
            except Exception:
                if not proc.is_alive():
                    if self.state and self.state["phase"] not in ("done", "failed", "cancelled"):
                        self._finish(dict(phase="failed", error="training process ended unexpectedly"))
                    return
                continue
            if m["phase"] in ("done", "failed"):
                self._finish(m)
                return
            st = dict(self.state)
            st.update({k: v for k, v in m.items()})
            if m.get("epoch"):
                st["history"] = self.state["history"] + [{k: m[k] for k in ("epoch", "train_loss", "val_loss",
                                                                              "val_auc", "val_brier") if k in m}]
            self.state = st
            hub.live("training", st)

    def _finish(self, m: dict):
        if not self.state or self.state["phase"] in ("done", "failed", "cancelled"):
            return
        st = dict(self.state)
        st.update(m)
        st["finished"] = time.time()
        self.state = st
        hub.live("training", st)
        body = dict(job_id=st["job_id"], phase=m["phase"])
        for k in ("candidate", "live_m1", "error", "seconds", "deployed"):
            if k in m:
                body[k] = m[k]
        store.emit("training", body)


job = Job()


class TrainReq(BaseModel):
    epochs: int = Field(default=40, ge=5, le=200)  # 40 = M1's own training length (m1_meta.json)


@router.post("/api/live/train")
def train(req: TrainReq, request: Request):
    p = S.staff(request, ("analyst", "auditor"))
    S.log_access(p, "start_training", f"{req.epochs} epochs")
    return job.start(p, req.epochs)


@router.post("/api/live/train/cancel")
def cancel(request: Request):
    p = S.staff(request, ("analyst", "auditor"))
    S.log_access(p, "cancel_training")
    job.cancel(p)
    return job.state


@router.get("/api/live/state")
def live_state(request: Request):
    p = S.session(request, "monitor") if S.app_of(request) == "monitor" else S.staff(request)
    last = store.last_seq()
    return dict(training=job.state, metrics=metrics_summary(), presence=hub.presence(), last_seq=last,
                recent=store.events_since(max(0, last - 40), 40), me=dict(user_id=p["user_id"], role=p["role"]))
