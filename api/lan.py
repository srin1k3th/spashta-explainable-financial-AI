"""Single-host, three-role Spashta demo for synthetic loan applications."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextlib import asynccontextmanager
import hashlib
import hmac
import json
import logging
import os
from pathlib import Path
import secrets
import time
from typing import Literal

import anyio
from fastapi import FastAPI, HTTPException, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from api.credit import application_row, form_data, prepare_model, score_application
from data.credit import persona
from engine.record.store import append, connect

Role = Literal["monitor", "applicant", "banker"]
ROLES = ("monitor", "applicant", "banker")
SESSION_SECONDS = 86400
ASSETS = Path(__file__).with_name("lan_ui")
LOGGER = logging.getLogger(__name__)


class Login(BaseModel):
    code: str = Field(max_length=256)


class Submission(BaseModel):
    inputs: dict[str, float] = Field(max_length=18)
    request_id: str = Field(min_length=1, max_length=80)


class Note(BaseModel):
    note: str = Field(min_length=1, max_length=1000)


class Review(Note):
    revision: int
    outcome: Literal["accepted", "dismissed"]


class Decision(BaseModel):
    revision: int
    decision: Literal["approved", "rejected"]


def same_origin(connection):
    return connection.headers.get("origin") == f"{connection.url.scheme.replace('ws', 'http', 1)}://{connection.url.netloc}"


def note_text(body):
    note = body.note.strip()
    if not note:
        raise HTTPException(422, "Add a note before submitting.")
    return note


def train_model(progress):
    # Training dependencies are loaded in the operator job, outside the event loop.
    from fixtures.train_stack import fit_stack

    blob, report, rows, _ = fit_stack(progress)
    progress("Selecting the twenty reference applications")
    return blob, report, prepare_model(blob, report, rows)


def model_summary(report):
    return {key: value for key, value in report.items()
            if key not in ("check_indices", "native_probabilities", "lan_training")}


class Demo:
    def __init__(self, path, codes):
        self.codes = {role: codes[role].encode() for role in ROLES}
        if any(not 16 <= len(code) <= 256 for code in self.codes.values()) or len(set(self.codes.values())) != 3:
            raise ValueError("Configure three distinct role passcodes of at least 16 bytes.")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = connect(path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS demo_config (key TEXT PRIMARY KEY, value BLOB);
            CREATE TABLE IF NOT EXISTS demo_case (id TEXT PRIMARY KEY, state TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS demo_model (
                id INTEGER PRIMARY KEY CHECK (id=1), blob BLOB NOT NULL, report TEXT NOT NULL
            );
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO demo_config VALUES ('signing-key', ?)", (secrets.token_bytes(32),))
        self.key = self.db.execute("SELECT value FROM demo_config WHERE key='signing-key'").fetchone()[0]
        self.cases = {}
        for (raw,) in self.db.execute("SELECT state FROM demo_case ORDER BY rowid").fetchall():
            case = json.loads(raw)
            if case["status"] in ("queued", "scoring"):
                case.update(status="failed", stage="Interrupted by host restart. Re-score to retry.")
                self.save(case, "score_interrupted")
            self.cases[case["id"]] = case
        self.active = None
        self.training = {"state": "idle", "stages": [], "report": None}
        self.sockets = {}
        self.jobs = set()
        self.scorer = ThreadPoolExecutor(max_workers=1, thread_name_prefix="spashta-score")

    async def load_model(self):
        row = self.db.execute("SELECT blob, report FROM demo_model WHERE id=1").fetchone()
        if row:
            blob, raw = row
            report = json.loads(raw)
            try:
                self.active = await asyncio.to_thread(prepare_model, blob, report)
            except Exception:
                LOGGER.exception("Could not load the prior LAN model")
                self.training.update(state="failed", error="Saved model could not load. Train the stack again.")
            else:
                self.training.update(report.get("lan_training", {}), state="ready", report=model_summary(report))

    def save(self, case, event):
        with self.db:
            self.db.execute(
                "INSERT INTO demo_case VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET state=excluded.state",
                (case["id"], json.dumps(case, allow_nan=False)),
            )
            append(self.db, case["owner"], case["id"], event,
                   {key: val for key, val in case.items() if key not in ("owner", "requests", "history")})
        self.cases[case["id"]] = case

    def signature(self, role, payload):
        return hmac.new(self.key, role.encode() + b"\0" + self.codes[role] + b"\0" + payload.encode(),
                        hashlib.sha256).hexdigest()

    def token(self, role, sid):
        payload = f"{sid}.{int(time.time()) + SESSION_SECONDS}"
        return f"{payload}.{self.signature(role, payload)}"

    def session(self, connection, role):
        value = connection.cookies.get(f"spashta_{role}", "")
        if len(value) > 160:
            return None
        sid, _, tail = value.partition(".")
        expiry, _, signature = tail.partition(".")
        if len(sid) == 32 and sid.isascii() and expiry.isascii() and expiry.isdecimal() and signature.isascii():
            if int(expiry) > time.time() and hmac.compare_digest(signature, self.signature(role, f"{sid}.{expiry}")):
                return sid, int(expiry)
        return None

    def publish(self, owner=None, roles=ROLES):
        for signal, (role, sid) in self.sockets.items():
            if role in roles and (role != "applicant" or owner is None or owner == sid):
                signal.set()

    def snapshot(self, role, sid):
        cases = []
        for case in reversed(list(self.cases.values())):
            if role == "applicant" and case["owner"] != sid:
                continue
            if role == "monitor":
                cases.append({key: case[key] for key in ("id", "revision", "status", "stage", "result", "updated_at")}
                             | {"partial_shap": case.get("partial_shap")})
                continue
            view = {key: value for key, value in case.items() if key not in ("owner", "requests", "partial_shap")}
            if role == "applicant":
                view["result"] = applicant_result(case["result"])
                view["history"] = [
                    {**entry, "result": applicant_result(entry["result"])} for entry in case["history"]
                ]
            cases.append(view)
        state = {"type": "snapshot", "model_ready": self.active is not None, "cases": cases}
        if role == "monitor":
            state.update(training=self.training, connections={
                target: sum(role == target for role, _ in self.sockets.values()) for target in ROLES
            })
        return state

    def start(self, coroutine):
        job = asyncio.create_task(coroutine)
        self.jobs.add(job)
        job.add_done_callback(self.jobs.discard)

    def start_training(self):
        if self.training["state"] == "running":
            raise HTTPException(409, "Training is already running.")
        self.training = {"state": "running", "started_at": time.time(), "stages": [], "report": None}
        self.publish(roles=("monitor",))
        self.start(self.train())

    async def train(self):
        loop = asyncio.get_running_loop()
        start = time.perf_counter()

        def stage(name, elapsed, metrics):
            self.training["stages"].append({"name": name, "elapsed_ms": elapsed, "metrics": metrics})
            self.publish(roles=("monitor",))

        def progress(name, **metrics):
            loop.call_soon_threadsafe(stage, name, (time.perf_counter() - start) * 1000, metrics)

        try:
            blob, report, model = await asyncio.to_thread(train_model, progress)
            report["lan_training"] = {"stages": self.training["stages"],
                                      "elapsed_ms": (time.perf_counter() - start) * 1000}
            with self.db:
                self.db.execute("INSERT OR REPLACE INTO demo_model VALUES (1, ?, ?)", (blob, json.dumps(report)))
            self.active = model
        except Exception as exc:
            LOGGER.exception("LAN stack training failed")
            self.training.update(state="failed", error=f"{type(exc).__name__}: {exc}",
                                 elapsed_ms=(time.perf_counter() - start) * 1000)
        else:
            self.training.update(report["lan_training"], state="ready", report=model_summary(report))
        self.publish()

    def queue(self, sid, submission, previous=None):
        if self.active is None:
            raise HTTPException(503, "The operator needs to train the stack first.")
        if sum(case["status"] in ("queued", "scoring") for case in self.cases.values()) >= 12:
            raise HTTPException(429, "The scoring queue is full. Try again shortly.")
        row = application_row(submission.inputs)
        case = {
            "id": previous["id"] if previous else secrets.token_hex(8),
            "owner": sid,
            "revision": previous["revision"] + 1 if previous else 1,
            "inputs": submission.inputs,
            "status": "queued",
            "stage": "Waiting for the scoring worker",
            "result": None,
            "decision": None,
            "dispute": None,
            "requests": [*(previous["requests"] if previous else []), submission.request_id],
            "history": [],
            "updated_at": time.time(),
        }
        if previous:
            archived = {key: previous[key] for key in ("revision", "inputs", "status", "result", "decision", "dispute")}
            case["history"] = [*previous["history"], archived]
        self.save(case, "rescore_queued" if previous else "submission_queued")
        self.publish(owner=sid)
        self.start(self.score(case, row, self.active))
        return {"id": case["id"], "revision": case["revision"]}

    async def score(self, case, row, active):
        loop = asyncio.get_running_loop()

        def stage(name, metrics):
            case.update(status="scoring", stage=name)
            if "shap" in metrics:
                case["partial_shap"] = metrics["shap"]
            self.publish(owner=case["owner"])

        def progress(name, **metrics):
            loop.call_soon_threadsafe(stage, name, metrics)

        try:
            result = await loop.run_in_executor(self.scorer, score_application, row, active, progress)
            # Reject incomplete or non-finite results before writing the decision.
            json.dumps(result, allow_nan=False)
        except Exception:
            LOGGER.exception("Scoring failed for %s", case["id"])
            case.pop("partial_shap", None)
            case.update(status="failed", stage="Scoring failed. Re-score to retry.", updated_at=time.time())
            self.save(case, "score_failed")
        else:
            case.pop("partial_shap", None)
            case.update(status="scored", stage="Explanations complete", result=result, updated_at=time.time())
            self.save(case, "scored")
        self.publish(owner=case["owner"])

    def get_case(self, case_id, owner=None):
        case = self.cases.get(case_id)
        if case is None or (owner is not None and case["owner"] != owner):
            raise HTTPException(404, "Application not found.")
        return case


def applicant_result(result):
    if result is None:
        return None
    reasons = []
    for term in (term for term in result["shap"]["terms"] if not term["sensitive"] and term["pp"] != 0):
        magnitude = abs(term["pp"])
        reasons.append({"field": term["field"], "direction": "higher" if term["pp"] > 0 else "lower",
                        "range": "under 1 pp" if magnitude < 1 else "1–5 pp" if magnitude < 5 else "5+ pp"})
        if len(reasons) == 3:
            break
    return {"recommendation": "Review advised" if result["denied"] else "Below the demo cutoff", "reasons": reasons}


def create_app(path, codes):
    @asynccontextmanager
    async def lifespan(app):
        demo = Demo(path, codes)
        app.state.demo = demo
        try:
            await demo.load_model()
            yield
        finally:
            await asyncio.gather(*demo.jobs, return_exceptions=True)
            demo.scorer.shutdown()
            demo.db.close()

    app = FastAPI(title="Spashta LAN", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def same_origin_and_cache(request, call_next):
        if request.method == "POST" and not same_origin(request):
            return Response(status_code=403)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        return response

    def require(request, role):
        demo = request.app.state.demo
        session = demo.session(request, role)
        if session is None:
            raise HTTPException(401, "Sign in to this role.")
        return demo, session[0]

    @app.get("/")
    async def home():
        return RedirectResponse("/applicant")

    @app.get("/monitor")
    @app.get("/applicant")
    @app.get("/banker")
    async def screen():
        return FileResponse(ASSETS / "index.html")

    @app.post("/lan/{role}/login", status_code=204)
    async def login(role: Role, body: Login, request: Request):
        demo = request.app.state.demo
        if not hmac.compare_digest(body.code.encode(), demo.codes[role]):
            raise HTTPException(401, "Incorrect role passcode.")
        session = demo.session(request, role)
        sid = session[0] if session else secrets.token_hex(16)
        response = Response(status_code=204)
        response.set_cookie(f"spashta_{role}", demo.token(role, sid), max_age=SESSION_SECONDS,
                            httponly=True, samesite="strict", secure=request.url.scheme == "https")
        return response

    @app.get("/lan/{role}/state")
    async def state(role: Role, request: Request):
        demo, sid = require(request, role)
        return demo.snapshot(role, sid)

    @app.websocket("/ws/{role}")
    async def events(role: Role, socket: WebSocket):
        demo = socket.app.state.demo
        session = demo.session(socket, role)
        if not same_origin(socket) or session is None:
            await socket.close(code=1008)
            return
        sid, expiry = session
        await socket.accept()
        signal = asyncio.Event()
        demo.sockets[signal] = (role, sid)
        demo.publish(roles=("monitor",))
        signal.set()

        async def send_states():
            while True:
                await signal.wait()
                signal.clear()
                await socket.send_json(demo.snapshot(role, sid))

        async def wait_disconnect():
            while (await socket.receive())["type"] != "websocket.disconnect":
                pass

        try:
            with anyio.move_on_after(max(0, expiry - time.time())) as session_timeout:
                async with anyio.create_task_group() as group:
                    async def run_until_closed(action):
                        try:
                            await action()
                        except (WebSocketDisconnect, OSError):
                            pass
                        finally:
                            group.cancel_scope.cancel()

                    group.start_soon(run_until_closed, send_states)
                    group.start_soon(run_until_closed, wait_disconnect)
            if session_timeout.cancelled_caught:
                await socket.close(code=1008)
        finally:
            del demo.sockets[signal]
            demo.publish(roles=("monitor",))

    @app.post("/lan/monitor/train", status_code=202)
    async def train(request: Request):
        demo, _ = require(request, "monitor")
        demo.start_training()
        return {"state": "running"}

    @app.get("/lan/applicant/form")
    async def form(request: Request):
        require(request, "applicant")
        return form_data(persona("meena"))

    @app.post("/lan/applicant/applications", status_code=202)
    async def submit(body: Submission, request: Request):
        demo, sid = require(request, "applicant")
        for case in demo.cases.values():
            if case["owner"] == sid and body.request_id == case["requests"][0]:
                return {"id": case["id"], "revision": 1}
        return demo.queue(sid, body)

    @app.post("/lan/applicant/{case_id}/rescore", status_code=202)
    async def rescore(case_id: str, body: Submission, request: Request):
        demo, sid = require(request, "applicant")
        case = demo.get_case(case_id, sid)
        if body.request_id in case["requests"]:
            return {"id": case_id, "revision": case["requests"].index(body.request_id) + 1}
        if case["status"] not in ("scored", "failed") or (case["dispute"] or {}).get("outcome") == "open":
            raise HTTPException(409, "Wait for scoring or the dispute review to finish.")
        return demo.queue(sid, body, case)

    @app.post("/lan/applicant/{case_id}/dispute")
    async def dispute(case_id: str, body: Note, request: Request):
        demo, sid = require(request, "applicant")
        case = demo.get_case(case_id, sid)
        if case["decision"] != "rejected" or case["dispute"] is not None:
            raise HTTPException(409, "A dispute requires a rejected application with no existing dispute on this revision.")
        updated = {**case, "dispute": {"note": note_text(body), "outcome": "open"}, "updated_at": time.time()}
        demo.save(updated, "dispute_opened")
        demo.publish(owner=sid)
        return {"outcome": "open"}

    @app.post("/lan/banker/{case_id}/decision")
    async def decide(case_id: str, body: Decision, request: Request):
        demo, _ = require(request, "banker")
        case = demo.get_case(case_id)
        if body.revision != case["revision"] or case["status"] != "scored" or case["decision"] is not None:
            raise HTTPException(409, "This revision is no longer awaiting a decision.")
        demo.save({**case, "decision": body.decision, "updated_at": time.time()}, "banker_decision")
        demo.publish(owner=case["owner"])
        return {"decision": body.decision}

    @app.post("/lan/banker/{case_id}/review")
    async def review(case_id: str, body: Review, request: Request):
        demo, _ = require(request, "banker")
        case = demo.get_case(case_id)
        if body.revision != case["revision"] or (case["dispute"] or {}).get("outcome") != "open":
            raise HTTPException(409, "This dispute is no longer open.")
        resolved = {**case["dispute"], "outcome": body.outcome, "review_note": note_text(body)}
        demo.save({**case, "dispute": resolved, "updated_at": time.time()}, "dispute_reviewed")
        demo.publish(owner=case["owner"])
        return {"outcome": body.outcome}

    app.mount("/lan-assets", StaticFiles(directory=ASSETS), name="lan-assets")
    return app


def configured_app():
    codes = {role: os.environ.get(f"SPASHTA_{role.upper()}_CODE", "") for role in ROLES}
    return create_app(os.environ.get("SPASHTA_DB", "fixtures/out/lan.sqlite"), codes)
