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

from api import auth, fraud
from api.credit import application_row, form_data, prepare_model
from api.loan import analysis, programs, routes as loan_routes, workflow as wf
from api.loan.security import Security
from data.credit import persona
from engine.record.store import append, connect

Role = Literal["monitor", "applicant", "banker"]
ROLES = ("monitor", "applicant", "banker")
AuthRole = auth.AuthRole
ASSETS = Path(__file__).with_name("lan_ui")
LOGGER = logging.getLogger(__name__)


class Note(BaseModel):
    note: str = Field(min_length=1, max_length=1000)


class DisputeMessage(Note):
    revision: int


class Review(Note):
    revision: int
    outcome: Literal["accepted", "dismissed", "documents_requested"]
    apply_correction: bool = False


class StaffSubmission(BaseModel):
    inputs: dict[str, float] = Field(max_length=18)
    request_id: str = Field(min_length=1, max_length=80)
    revision: int | None = None


class Decision(BaseModel):
    revision: int
    decision: Literal["approved", "rejected"]
    note: str = Field(default="", max_length=1000)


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
        shared_demo_code = codes.get("shared_demo", "")
        if shared_demo_code:
            if len(shared_demo_code) != 6 or not shared_demo_code.isascii() or not shared_demo_code.isdecimal():
                raise ValueError("The shared demo passcode must be six ASCII digits.")
            self.codes = dict.fromkeys(ROLES, shared_demo_code.encode())
        else:
            self.codes = {role: codes[role].encode() for role in ROLES}
            if any(not 16 <= len(code) <= 256 for code in self.codes.values()) or len(set(self.codes.values())) != 3:
                raise ValueError("Configure three distinct role passcodes of at least 16 bytes.")
        self.applicant_email = codes.get("applicant_email", "").strip().lower()
        self.applicant_name = codes.get("applicant_name", "").strip()
        self.legacy_applicant_code = codes.get("legacy_applicant", "").encode()
        self.second_customer_code = codes.get("second_customer", "").encode()
        auditor = codes.get("auditor")
        if auditor:
            if not 16 <= len(auditor.encode()) <= 256 or auditor.encode() in self.codes.values():
                raise ValueError("Configure a distinct auditor passcode of at least 16 bytes.")
            self.codes["auditor"] = auditor.encode()
        if self.second_customer_code and (not 16 <= len(self.second_customer_code) <= 256
                                          or self.second_customer_code in self.codes.values()):
            raise ValueError("Configure a distinct second customer password of at least 16 bytes.")
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = connect(path)
        self.db.executescript("""
            CREATE TABLE IF NOT EXISTS demo_config (key TEXT PRIMARY KEY, value BLOB);
            CREATE TABLE IF NOT EXISTS demo_case (id TEXT PRIMARY KEY, state TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS demo_versions (version TEXT PRIMARY KEY, blob BLOB NOT NULL, report TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS demo_consults (id TEXT PRIMARY KEY, state TEXT NOT NULL);

            CREATE TABLE IF NOT EXISTS demo_model (
                id INTEGER PRIMARY KEY CHECK (id=1), blob BLOB NOT NULL, report TEXT NOT NULL
            );
        """)
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO demo_config VALUES ('signing-key', ?)", (secrets.token_bytes(32),))
        self.key = self.db.execute("SELECT value FROM demo_config WHERE key='signing-key'").fetchone()[0]
        self.security = Security(self.db)
        self.challenges = wf.Challenges(self.key)
        self.consults = {cid: json.loads(raw) for cid, raw in self.db.execute("SELECT * FROM demo_consults")}
        self.cases = {}
        for (raw,) in self.db.execute("SELECT state FROM demo_case ORDER BY rowid").fetchall():
            case = json.loads(raw)
            case.setdefault("created_at", case["updated_at"])
            case.setdefault("reference", "SPA-" + case["id"].upper())
            case.setdefault("checks", [])
            case["checks"] = [item for item in case["checks"] if item["status"] != "running"]
            if case["status"] in ("queued", "scoring"):
                case.update(status="failed", stage="Interrupted by host restart. Re-score to retry.")
                self.save(case, "score_interrupted")
            self.cases[case["id"]] = case
        self.active = None
        self.training = {"state": "idle", "stages": [], "report": None}
        self.sockets = {}
        self.fraud = fraud.Fraud(self.db, self.publish)
        self.jobs = set()
        self.scorer = ThreadPoolExecutor(max_workers=1, thread_name_prefix="spashta-score")
        self.diagnostics = ThreadPoolExecutor(max_workers=1, thread_name_prefix="spashta-review")
        self.models = {}
        self.references = {}
        self.reports = {}
        self.model_lock = asyncio.Lock()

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
                self.models[report["sha256"]] = self.active
                with self.db:
                    self.db.execute("INSERT OR IGNORE INTO demo_versions VALUES (?, ?, ?)", (report["sha256"], blob, raw))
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

    def update(self, case, event, **changes):
        updated = {**case, **changes, "updated_at": time.time()}
        self.save(updated, event)
        self.publish(owner=case["owner"])
        return updated

    async def worker(self, function, *args):
        return await asyncio.get_running_loop().run_in_executor(self.diagnostics, function, *args)

    async def version(self, version):
        async with self.model_lock:
            if version not in self.models:
                row = self.db.execute("SELECT blob, report FROM demo_versions WHERE version=?", (version,)).fetchone()
                if row is None:
                    raise HTTPException(409, "This older model artifact is unavailable for replay.")
                self.models[version] = await self.worker(prepare_model, row[0], json.loads(row[1]))
            return self.models[version]

    async def reference(self, model):
        async with self.model_lock:
            if model[-1] not in self.references:
                self.references[model[-1]] = await self.worker(analysis.risk_reference, model)
            return self.references[model[-1]]

    async def report(self, refresh):
        active = self.active
        version = active[-1]
        if refresh:
            self.reports.pop(version, None)
        async with self.model_lock:
            if version not in self.reports:
                self.reports[version] = await self.worker(analysis.portfolio, active)
            return {"version": version, **self.reports[version]}

    def save_consult(self, consult, event):
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO demo_consults VALUES (?, ?)", (consult["id"], json.dumps(consult)))
            append(self.db, consult["owner"], consult["id"], event,
                   {key: value for key, value in consult.items() if key not in ("owner", "profile")})
        self.consults[consult["id"]] = consult
        self.publish(owner=consult["owner"])

    def consult_view(self, consult, role):
        view = {k: v for k, v in consult.items() if k not in ("owner", "profile")}
        if role == "banker":
            report = programs.officer_view(programs.recommend(consult["profile"]))
            view["program"] = next(item for item in report["items"] if item["id"] == consult["program_id"])
        return view

    def signature(self, role, payload):
        return hmac.new(self.key, role.encode() + b"\0" + self.codes.get(role, b"") + b"\0" + payload.encode(),
                        hashlib.sha256).hexdigest()

    def token(self, role, sid, expiry):
        payload = f"{sid}.{expiry}.{secrets.token_hex(8)}"
        return f"{payload}.{self.signature(role, payload)}"

    def session(self, connection, role, touch=False):
        if role not in self.codes:
            return None
        value = connection.cookies.get(f"spashta_{role}", "")
        if len(value) > 160 or not value.isascii():
            return None
        payload, _, signature = value.rpartition(".")
        parts = payload.split(".")
        if len(parts) not in (2, 3):
            return None
        sid, expiry = parts[:2]
        if (len(sid) == 32 and expiry.isdecimal() and int(expiry) > time.time()
                and hmac.compare_digest(signature, self.signature(role, payload))
                and self.security.verify(value, role, sid, int(expiry), touch, legacy=len(parts) == 2)):
            return sid, int(expiry)
        return None

    def publish(self, owner=None, roles=ROLES):
        for signal, (role, sid) in self.sockets.items():
            if role in roles and (role != "applicant" or owner is None or owner == sid):
                signal.set()

    def applicant_display_name(self, owner):
        if self.applicant_name and owner == auth.account_id(self.key, "applicant"):
            return self.applicant_name
        return ""

    def snapshot(self, role, sid):
        cases = []
        for case in reversed(list(self.cases.values())):
            if role == "applicant" and case["owner"] != sid:
                continue
            if role == "monitor":
                cases.append({key: case[key] for key in ("id", "revision", "status", "stage", "result", "updated_at")}
                             | {"partial_shap": case.get("partial_shap")})
                continue
            cases.append(self.case_view(case, role))
        state = {"type": "snapshot", "model_ready": self.active is not None, "cases": cases,
                 "payments": self.fraud.snapshot(role, sid)}
        if role == "applicant":
            state["display_name"] = self.applicant_display_name(sid)
        if role == "monitor":
            state.update(training=self.training, connections={
                target: sum(role == target for role, _ in self.sockets.values()) for target in ROLES
            })
        else:
            state["consults"] = [self.consult_view(item, role) for item in reversed(list(self.consults.values()))
                                 if role == "banker" or item["owner"] == sid]
        return state

    def case_view(self, case, role):
        view = {key: value for key, value in case.items() if key not in ("owner", "requests", "partial_shap")}
        if name := self.applicant_display_name(case["owner"]):
            view["display_name"] = name
        if role != "applicant":
            return view
        view["result"] = applicant_result(case["result"])
        view["history"] = [{**item, "result": applicant_result(item["result"])} for item in case["history"]]
        return view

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
                raw = json.dumps(report)
                self.db.execute("INSERT OR REPLACE INTO demo_model VALUES (1, ?, ?)", (blob, raw))
                self.db.execute("INSERT OR IGNORE INTO demo_versions VALUES (?, ?, ?)", (report["sha256"], blob, raw))
            self.active = model
            self.models[report["sha256"]] = model
        except Exception as exc:
            LOGGER.exception("LAN stack training failed")
            self.training.update(state="failed", error=f"{type(exc).__name__}: {exc}",
                                 elapsed_ms=(time.perf_counter() - start) * 1000)
        else:
            self.training.update(report["lan_training"], state="ready", report=model_summary(report))
        self.publish()

    def can_rescore(self, case, revision):
        if (revision != case["revision"] or case["status"] not in ("scored", "failed")
                or (case["dispute"] or {}).get("outcome") in ("open", "documents_requested")
                or (case.get("online") or {}).get("acceptance")):
            raise HTTPException(409, "This revision is unavailable for rescore.")

    def queue(self, sid, inputs, request_id, previous=None, online=None):
        if self.active is None:
            raise HTTPException(503, "The operator needs to train the stack first.")
        if sum(case["status"] in ("queued", "scoring") for case in self.cases.values()) >= 12:
            raise HTTPException(429, "The scoring queue is full. Try again shortly.")
        row = application_row(inputs)
        case_id = previous["id"] if previous else secrets.token_hex(8)
        case = {
            "id": case_id,
            "reference": previous["reference"] if previous else "SPA-" + case_id.upper(),
            "created_at": previous["created_at"] if previous else time.time(),
            "owner": sid,
            "revision": previous["revision"] + 1 if previous else 1,
            "inputs": inputs,
            "online": online,
            "checks": [],
            "status": "queued",
            "stage": "Waiting for the scoring worker",
            "result": None,
            "decision": None,
            "dispute": None,
            "requests": [*(previous["requests"] if previous else []), request_id],
            "history": [],
            "updated_at": time.time(),
        }
        if previous:
            archived = {key: previous.get(key) for key in ("revision", "inputs", "status", "result", "decision",
                                                            "dispute", "checks", "online", "decision_note")}
            case["history"] = [*previous["history"], archived]
        self.save(case, "rescore_queued" if previous else "submission_queued")
        self.publish(owner=sid)
        self.start(self.score(case, row, self.active))
        return {"id": case["id"], "revision": case["revision"]}

    async def score(self, case, row, active):
        loop = asyncio.get_running_loop()

        def stage(name, metrics):
            live = self.cases[case["id"]]
            live.update(status="scoring", stage=name)
            if "shap" in metrics:
                live["partial_shap"] = metrics["shap"]
            self.publish(owner=case["owner"])

        def progress(name, **metrics):
            loop.call_soon_threadsafe(stage, name, metrics)

        try:
            fixture = (case.get("online") or {}).get("fixture", "meena")
            result = await loop.run_in_executor(self.scorer, analysis.assess, row, active, case["inputs"], fixture, progress)
            # Reject incomplete or non-finite results before writing the decision.
            json.dumps(result, allow_nan=False)
        except Exception:
            LOGGER.exception("Scoring failed for %s", case["id"])
            case = self.cases[case["id"]]
            case.pop("partial_shap", None)
            case.update(status="failed", stage="Scoring failed. Re-score to retry.", updated_at=time.time())
            self.save(case, "score_failed")
        else:
            case = self.cases[case["id"]]
            case.pop("partial_shap", None)
            case.update(status="scored", stage="Explanations complete", result=result, updated_at=time.time())
            if case["online"]:
                case["online"] = wf.event_time(case["online"], "Model recommendation ready")
            self.save(case, "scored")
        self.publish(owner=case["owner"])

    def finish_check(self, case_id, revision, check_id, view):
        case = self.get_case(case_id)
        current = case if case["revision"] == revision else next(
            (item for item in case["history"] if item["revision"] == revision), None)
        if current is None:
            return
        checks = [item for item in (current.get("checks") or []) if item["id"] != check_id]
        if view is not None:
            checks.append({"id": check_id, "status": "complete", **view})
        if current is case:
            self.update(case, "what_if_finished", checks=checks)
        else:
            history = [{**item, "checks": checks} if item["revision"] == revision else item for item in case["history"]]
            self.update(case, "what_if_finished", history=history)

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
    review = result.get("review", {})
    groups = [{"name": g["name"], "confirmed": g["confirmed"], "share": round(g["share"], 1)}
              for g in review.get("groups", []) if not g["sensitive"]]
    findings = [{k: v for k, v in item.items() if k != "probability"} for item in result.get("findings", [])]
    scenarios = [{k: v for k, v in item.items() if k != "probability"} for item in result.get("scenarios", [])]
    return {"recommendation": "Review advised" if result["denied"] else "Below the demo cutoff", "reasons": reasons,
            "groups": groups, "findings": findings, "scenarios": scenarios}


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
            demo.diagnostics.shutdown()
            demo.db.close()

    app = FastAPI(title="Spashta LAN", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def same_origin_and_cache(request, call_next):
        if request.method == "POST" and not same_origin(request):
            response = Response(status_code=403)
        else:
            response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["X-Frame-Options"] = "SAMEORIGIN"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; style-src 'self' 'unsafe-inline'; frame-ancestors 'self'; object-src 'none'; "
            "base-uri 'none'; form-action 'self'; connect-src 'self' ws: wss:"
        )
        return response

    def require(request, role):
        demo = request.app.state.demo
        session = demo.session(request, role, touch=True)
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

    def require_auditor(request):
        demo = request.app.state.demo
        if "auditor" in demo.codes:
            return require(request, "auditor")
        return require(request, "monitor")

    auth.install(app, require)

    @app.get("/lan/{role}/session")
    async def session_info(role: AuthRole, request: Request):
        demo, sid = require(request, role)
        return {"history": demo.security.history(role, sid), "separate_auditor": "auditor" in demo.codes}

    @app.post("/lan/{role}/logout", status_code=204)
    async def logout(role: AuthRole, request: Request):
        demo, sid = require(request, role)
        demo.security.revoke(request.cookies[f"spashta_{role}"], role, sid)
        demo.publish(roles=ROLES)
        response = Response(status_code=204)
        response.delete_cookie(f"spashta_{role}")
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
                with anyio.move_on_after(15) as heartbeat:
                    await signal.wait()
                if not demo.session(socket, role):
                    await socket.close(code=1008)
                    return
                if not heartbeat.cancelled_caught:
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
    async def form(request: Request, fixture: Literal["meena", "arjun", "farida"] = "meena"):
        require(request, "applicant")
        return {**form_data(persona(fixture)), "consents": wf.CONSENTS, "required": sorted(wf.REQUIRED),
                "purposes": wf.PURPOSES, "locked": sorted(wf.SENSITIVE)}

    @app.get("/lan/banker/form")
    async def staff_form(request: Request):
        require(request, "banker")
        return form_data(persona("meena"))

    @app.post("/lan/banker/applications", status_code=202)
    async def staff_create(body: StaffSubmission, request: Request):
        demo, sid = require(request, "banker")
        owner = "staff:" + sid
        for case in demo.cases.values():
            if case["owner"] == owner and case["requests"][0] == body.request_id:
                return {"id": case["id"], "revision": 1}
        demo.security.event("banker", sid, "staff_application")
        return demo.queue(owner, body.inputs, body.request_id)

    @app.post("/lan/banker/{case_id}/rescore", status_code=202)
    async def staff_rescore(case_id: str, body: StaffSubmission, request: Request):
        demo, sid = require(request, "banker")
        case = demo.get_case(case_id)
        if body.request_id in case["requests"]:
            return {"id": case_id, "revision": case["requests"].index(body.request_id) + 1}
        demo.can_rescore(case, body.revision)
        application_row(body.inputs)
        online = case.get("online")
        if not wf.consent_valid(online):
            raise HTTPException(409, "A required consent was withdrawn.")
        if online:
            online = {**wf.event_time(online, "Staff re-score"), "acceptance": None,
                      "quote": wf.disclosure(body.inputs, online["offer"])}
        demo.security.event("banker", sid, "staff_rescore", case_id)
        return demo.queue(case["owner"], body.inputs, body.request_id, case, online)

    @app.post("/lan/applicant/{case_id}/dispute")
    async def dispute(case_id: str, body: Note, request: Request):
        demo, sid = require(request, "applicant")
        case = demo.get_case(case_id, sid)
        previous = case["dispute"]
        if case["decision"] != "rejected" or (previous and previous["outcome"] not in ("open", "documents_requested")):
            raise HTTPException(409, "A dispute requires a rejection or a request for documents.")
        note = note_text(body)
        step = "Submitted" if not previous else (
            "Documents supplied" if previous["outcome"] == "documents_requested" else "Applicant message")
        dispute = {**(previous or {}), "note": note, "outcome": "open",
                   "history": [*(previous or {}).get("history", []),
                               {"at": wf.iso(), "step": step, "note": note}]}
        demo.update(case, "dispute_opened", dispute=dispute)
        return {"outcome": "open"}

    @app.post("/lan/banker/{case_id}/decision")
    async def decide(case_id: str, body: Decision, request: Request):
        demo, actor = require(request, "banker")
        case = demo.get_case(case_id)
        if body.revision != case["revision"] or case["status"] != "scored" or case["decision"] is not None:
            raise HTTPException(409, "This revision is no longer awaiting a decision.")
        online = case.get("online")
        if body.decision == "approved" and not wf.consent_valid(online):
            raise HTTPException(409, "A required consent was withdrawn.")
        demo.security.event("banker", actor, "decision_" + body.decision, case_id)
        if online:
            online = wf.event_time(online, "Banker " + body.decision)
        demo.update(case, "banker_decision", decision=body.decision, decision_note=body.note.strip(), online=online)
        return {"decision": body.decision}

    @app.post("/lan/banker/{case_id}/dispute-message")
    async def banker_dispute_message(case_id: str, body: DisputeMessage, request: Request):
        demo, actor = require(request, "banker")
        case = demo.get_case(case_id)
        dispute = case["dispute"]
        if (body.revision != case["revision"] or not dispute
                or dispute["outcome"] not in ("open", "documents_requested")):
            raise HTTPException(409, "This dispute can no longer receive replies.")
        message = {"at": wf.iso(), "step": "Bank message", "note": note_text(body)}
        demo.security.event("banker", actor, "dispute_message", case_id)
        demo.update(case, "dispute_message", dispute={
            **dispute, "history": [*dispute.get("history", []), message],
        })
        return {"outcome": dispute["outcome"]}

    @app.post("/lan/banker/{case_id}/review")
    async def review(case_id: str, body: Review, request: Request):
        demo, actor = require(request, "banker")
        case = demo.get_case(case_id)
        if body.revision != case["revision"] or (case["dispute"] or {}).get("outcome") != "open":
            raise HTTPException(409, "This dispute is no longer open.")
        note = note_text(body)
        resolved = {**case["dispute"], "outcome": body.outcome, "review_note": note,
                    "history": [*case["dispute"].get("history", []),
                                {"at": wf.iso(), "step": body.outcome, "note": note}]}
        demo.security.event("banker", actor, "dispute_" + body.outcome, case_id)
        if body.outcome == "accepted" and body.apply_correction:
            findings = case["result"].get("findings", [])
            if not findings or not wf.consent_valid(case.get("online")):
                raise HTTPException(409, "No supported correction or consent remains on this revision.")
            item = findings[0]
            inputs = {**case["inputs"], item["field"]: item["correction"]}
            online = case.get("online")
            if online:
                online = wf.event_time(online, "Evidence correction accepted")
            corrected = demo.queue(case["owner"], inputs, secrets.token_hex(16), {**case, "dispute": resolved}, online)
            return {"outcome": body.outcome, **corrected}
        demo.update(case, "dispute_reviewed", dispute=resolved)
        return {"outcome": body.outcome}

    app.include_router(loan_routes.install(require, require_auditor))
    app.include_router(fraud.routes(require))
    app.mount("/lan-assets", StaticFiles(directory=ASSETS), name="lan-assets")
    return app


def configured_app():
    codes = {role: os.environ.get(f"SPASHTA_{role.upper()}_CODE", "") for role in ROLES}
    codes["legacy_applicant"] = os.environ.get("SPASHTA_LEGACY_APPLICANT_CODE", "")
    codes["second_customer"] = os.environ.get("SPASHTA_SECOND_CUSTOMER_CODE", "")
    codes["auditor"] = os.environ.get("SPASHTA_AUDITOR_CODE", "")
    codes["shared_demo"] = os.environ.get("SPASHTA_SHARED_DEMO_CODE", "")
    codes["applicant_email"] = os.environ.get("SPASHTA_APPLICANT_EMAIL", "")
    codes["applicant_name"] = os.environ.get("SPASHTA_APPLICANT_NAME", "")
    return create_app(os.environ.get("SPASHTA_DB", "fixtures/out/lan.sqlite"), codes)
