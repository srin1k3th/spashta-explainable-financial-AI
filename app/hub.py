"""Live event hub for the three-screen demo: one WebSocket per screen, scoped to who is signed in.

    applicant PC  ->  /applicant  (customer app, sp_c cookie)   hears only events about their own record
    banker PC     ->  /banker     (bank console, sp_b cookie)   hears every case event, training, metrics
    monitor PC    ->  /monitor    (bank console as MON-401)     hears the same, read-only, for the audience

Routes, one per screen, each with its own sign-in (cookie):
    /ws/applicant?since=N   customer app session (sp_c)   own-record events only
    /ws/banker?since=N      bank console session (sp_b)   case events + training progress
    /ws/monitor?since=N     monitor session (sp_m, MON-401 only)   everything: case events, training,
                            explanation metrics, which screens are connected
    /ws?app=customer|bank|monitor  the same three, by parameter (kept for older pages)

Protocol (JSON text frames):
    client connects   with since=<last seq seen, or -1 for "from now">
    server -> hello   {type, last_seq, me, snapshot: {training, metrics, presence}}
    server -> event   {type, seq, ts, kind, body}         stored events, in order, replayed first from since+1
    server -> live    {type, kind, body}                  transient (training step, presence); never replayed,
                                                           but the latest state is in every hello snapshot
    server -> ping    every 15 s; the session is re-checked without counting as activity
    server -> bye     {type, reason} then close 4401 when the session ends
    client -> ping    optional; answered with pong

Recovery: the client remembers the last seq it saw. After a drop it reconnects with backoff and passes
since=<that seq>: the hub replays every stored event it missed (scoped), then streams. Transient state
(training progress) comes back through the snapshot, so a reloaded monitor shows the current epoch at once.

Security: the session cookie of the named app is required (same sign-in, same idle rules); the Origin
header must match the Host (blocks cross-site WebSocket hijacking); roles and scope come from the session.
Thread safety: events are produced in worker threads (FastAPI runs sync endpoints in a thread pool, and
training runs in its own process); they reach the event loop only through call_soon_threadsafe.
"""
from __future__ import annotations

import asyncio
import json
import time
from collections import Counter
from urllib.parse import urlparse

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app import security as S
from app import store

router = APIRouter()
STAFF_ROLES = {"officer", "analyst", "auditor"}
CHANNEL = {"customer": "applicant", "bank": "banker", "monitor": "monitor"}
BANKER_LIVE = {"training"}               # transient kinds the banker channel gets
MONITOR_ONLY_EVENTS = {"explain_metric"}  # stored kinds only the monitor channel gets
REPLAY_MAX = 2000
QUEUE_MAX = 500
PING_EVERY = 15.0


def scope(p: dict, ev: dict) -> dict | None:
    """What this principal may see of one event; None means not at all."""
    if p["role"] == "applicant":
        aid = ev["body"].get("applicant_id")
        return ev if aid == p["user_id"] else None
    if p["role"] == "monitor":
        return ev
    if p["role"] in STAFF_ROLES:
        return None if ev["kind"] in MONITOR_ONLY_EVENTS else ev
    return None


def wants_live(p: dict, kind: str) -> bool:
    if p["role"] == "monitor":
        return True
    return p["role"] in STAFF_ROLES and kind in BANKER_LIVE


class Hub:
    def __init__(self):
        self.loop: asyncio.AbstractEventLoop | None = None
        self.conns: dict[int, tuple[dict, asyncio.Queue]] = {}
        self.transient: dict[str, dict] = {}  # latest transient state by kind (training progress)
        store._listeners.append(self.publish)

    # ------------------------------------------------ producers (any thread)
    def publish(self, ev: dict):
        self._post(dict(type="event", **ev))

    def live(self, kind: str, body: dict):
        """A transient update: delivered now, kept only as the latest state for snapshots."""
        self.transient[kind] = body
        self._post(dict(type="live", kind=kind, body=body, ts=time.time()))

    def _post(self, msg: dict):
        loop = self.loop
        if loop is None or loop.is_closed():
            return
        try:
            loop.call_soon_threadsafe(self._fanout, msg)
        except RuntimeError:  # loop shutting down
            pass

    # ------------------------------------------------ event loop side
    def _fanout(self, msg: dict):
        for cid, (p, q) in list(self.conns.items()):
            if msg["type"] == "event":
                if scope(p, msg) is None:
                    continue
            elif not wants_live(p, msg["kind"]):
                continue
            try:
                q.put_nowait(msg)
            except asyncio.QueueFull:  # too slow: drop it; the client reconnects and replays
                self.conns.pop(cid, None)

    def presence(self) -> dict:
        c = Counter(p["role"] for p, _ in self.conns.values())
        ch = Counter(CHANNEL[p["app"]] for p, _ in self.conns.values())
        return dict(total=sum(c.values()), by_role=dict(c), by_channel=dict(ch))

    def snapshot(self, p: dict) -> dict:
        if p["role"] == "monitor":
            from app.live import metrics_summary
            return dict(training=self.transient.get("training"), metrics=metrics_summary(), presence=self.presence())
        if p["role"] in STAFF_ROLES:
            return dict(training=self.transient.get("training"))
        return {}


hub = Hub()


def _origin_ok(ws: WebSocket) -> bool:
    origin = ws.headers.get("origin")
    if not origin:  # non-browser clients (tests, curl) send none; the cookie still has to be valid
        return True
    return urlparse(origin).netloc == ws.headers.get("host")


@router.websocket("/ws/applicant")
async def ws_applicant(ws: WebSocket):
    await _serve(ws, "customer")


@router.websocket("/ws/banker")
async def ws_banker(ws: WebSocket):
    await _serve(ws, "bank")


@router.websocket("/ws/monitor")
async def ws_monitor(ws: WebSocket):
    await _serve(ws, "monitor")


@router.websocket("/ws")
async def ws_endpoint(ws: WebSocket):
    await _serve(ws, ws.query_params.get("app", "customer"))


async def _serve(ws: WebSocket, app_name: str):
    if app_name not in S.COOKIE or not _origin_ok(ws):
        await ws.close(code=4403)
        return
    p = S.session(ws, app_name, required=False)
    if p is None:
        await ws.close(code=4401)
        return
    await ws.accept()
    hub.loop = asyncio.get_running_loop()
    q: asyncio.Queue = asyncio.Queue(maxsize=QUEUE_MAX)
    cid = id(q)
    # register first so nothing published during replay is lost; dedupe by seq below
    hub.conns[cid] = (p, q)
    hub.live("presence", hub.presence())
    try:
        try:
            since = int(ws.query_params.get("since", "-1"))
        except ValueError:
            since = -1
        last = await asyncio.to_thread(store.last_seq)
        await ws.send_text(json.dumps(dict(type="hello", last_seq=last, channel=CHANNEL[app_name],
                                           me=dict(user_id=p["user_id"], role=p["role"], name=p["name"]),
                                           snapshot=hub.snapshot(p))))
        sent = since if since >= 0 else last
        if since >= 0:  # replay what was missed, scoped
            missed = await asyncio.to_thread(store.events_since, since, REPLAY_MAX)
            for ev in missed:
                sent = ev["seq"]
                if scope(p, ev) is not None:
                    await ws.send_text(json.dumps(dict(type="event", **ev)))
        reader = asyncio.create_task(_reader(ws, q))
        next_ping = time.monotonic() + PING_EVERY
        while True:
            try:
                msg = await asyncio.wait_for(q.get(), timeout=max(0.1, next_ping - time.monotonic()))
            except asyncio.TimeoutError:
                msg = None
            if reader.done():
                break
            if msg is None or time.monotonic() >= next_ping:
                alive = await asyncio.to_thread(S.session, ws, app_name, False, False)
                if alive is None:
                    await ws.send_text(json.dumps(dict(type="bye", reason="signed_out")))
                    await ws.close(code=4401)
                    break
                await ws.send_text(json.dumps(dict(type="ping", ts=time.time())))
                next_ping = time.monotonic() + PING_EVERY
            if msg is not None:
                if msg["type"] == "event" and msg["seq"] <= sent:
                    continue  # already replayed
                if msg["type"] == "event":
                    sent = msg["seq"]
                await ws.send_text(json.dumps(msg))
            if cid not in hub.conns:  # dropped for being slow
                await ws.close(code=4408)
                break
        reader.cancel()
    except (WebSocketDisconnect, RuntimeError):
        pass
    finally:
        hub.conns.pop(cid, None)
        hub.live("presence", hub.presence())


async def _reader(ws: WebSocket, q: asyncio.Queue):
    """Reads client frames. Replies go through the same queue so only one task ever sends."""
    while True:
        text = await ws.receive_text()
        if text in ("ping", '{"type":"ping"}'):
            try:
                q.put_nowait(dict(type="pong", ts=time.time()))
            except asyncio.QueueFull:
                pass
