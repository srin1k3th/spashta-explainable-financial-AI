"""Sign-in, sessions, one-time codes, roles, access log and security headers for the Spashta app.

Two apps share one server: the customer app and the bank console. Each has its own session cookie
(sp_c, sp_b), so the stage view can show both side by side in one browser.

Sign-in is two factors: ID + password, then a 6-digit one-time code (dynamic). In demo mode
(SPASHTA_DEMO=1, the default) the code is returned to the page and shown as a simulated text
message; no SMS is ever sent. Every account is synthetic.

Identity and role always come from the session, never from the request body or query.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time

from fastapi import HTTPException, Request, Response

from app import store

DEMO = os.getenv("SPASHTA_DEMO", "1") == "1"
DEMO_PASSWORD = os.getenv("SPASHTA_DEMO_PASSWORD", "Spashta@2026")  # synthetic accounts only
COOKIE = {"customer": "sp_c", "bank": "sp_b", "monitor": "sp_m"}  # three apps, three sessions
IDLE = {"customer": 10 * 60, "bank": 15 * 60, "monitor": 60 * 60}  # the audience screen sits untouched
ABSOLUTE = 12 * 3600
OTP_TTL, OTP_TRIES = 180, 3
LOCK_AFTER, LOCK_FOR = 5, 15 * 60
LEVEL = {"applicant": 0, "monitor": 0, "officer": 1, "analyst": 1, "auditor": 2}

STAFF = {  # synthetic staff accounts
    "OFF-101": dict(name="Officer Kavitha R.", role="officer"),
    "ANL-201": dict(name="Analyst Arun S.", role="analyst"),
    "AUD-301": dict(name="Auditor Farida M.", role="auditor"),
}
MONITORS = {  # the audience screen signs in to its own app, separate from the bank console
    "MON-401": dict(name="Demo monitor screen", role="monitor"),
}

_SALT = b"spashta-demo-salt"  # fixed so the demo is reproducible; per-account salt below
_ITER = 120_000


def _pbkdf2(password: str, user: str) -> bytes:
    return hashlib.pbkdf2_hmac("sha256", password.encode(), _SALT + user.encode(), _ITER)


_DEMO_HASH: dict[str, bytes] = {}


def check_password(user: str, password: str) -> bool:
    """Every synthetic account uses the demo password, hashed per account (PBKDF2-SHA256)."""
    if user not in _DEMO_HASH:
        _DEMO_HASH[user] = _pbkdf2(DEMO_PASSWORD, user)
    return hmac.compare_digest(_pbkdf2(password, user), _DEMO_HASH[user])


def _h(s: str) -> str:
    return hashlib.sha256(s.encode()).hexdigest()


def masked_mobile(user: str) -> str:
    d = int(_h("mobile" + user), 16) % 1000
    return f"+91 ••••• ••{d:03d}"


# ------------------------------------------------------------------ storage
SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, app TEXT, user_id TEXT, role TEXT,
  name TEXT, created REAL, last_seen REAL, ended REAL);
CREATE TABLE IF NOT EXISTS otps (challenge_id TEXT PRIMARY KEY, app TEXT, user_id TEXT, purpose TEXT,
  code_hash TEXT, created REAL, tries INTEGER, used INTEGER, body TEXT);
CREATE TABLE IF NOT EXISTS logins (seq INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, app TEXT, user_id TEXT,
  ok INTEGER, step TEXT);
CREATE TABLE IF NOT EXISTS access_log (seq INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, user_id TEXT,
  role TEXT, action TEXT, target TEXT);
"""


def db():
    c = store.db()
    if not getattr(store, "_sec_ready", None) is c:
        c.executescript(SCHEMA)
        store._sec_ready = c
    return c


def log_access(p: dict, action: str, target: str = ""):
    with store._lock:
        db().execute("INSERT INTO access_log (ts,user_id,role,action,target) VALUES (?,?,?,?,?)",
                     (time.time(), p["user_id"], p["role"], action, str(target)[:120]))
        db().commit()


def access_log(limit: int = 200) -> list[dict]:
    with store._lock:
        rows = db().execute("SELECT seq,ts,user_id,role,action,target FROM access_log ORDER BY seq DESC LIMIT ?",
                            (limit,)).fetchall()
    return [dict(seq=a, ts=b, user_id=c, role=d, action=e, target=f) for a, b, c, d, e, f in rows]


def _login_event(app: str, user: str, ok: bool, step: str):
    with store._lock:
        db().execute("INSERT INTO logins (ts,app,user_id,ok,step) VALUES (?,?,?,?,?)",
                     (time.time(), app, user, int(ok), step))
        db().commit()


def login_history(app: str, user: str, limit: int = 5) -> list[dict]:
    with store._lock:
        rows = db().execute("SELECT ts, ok, step FROM logins WHERE app=? AND user_id=? ORDER BY seq DESC LIMIT ?",
                            (app, user, limit)).fetchall()
    return [dict(ts=a, ok=bool(b), step=c) for a, b, c in rows]


def locked_until(app: str, user: str) -> float:
    """Five failed attempts (password or code) within 15 minutes lock the account for 15 minutes."""
    since = time.time() - LOCK_FOR
    with store._lock:
        rows = db().execute("SELECT ts, ok FROM logins WHERE app=? AND user_id=? AND ts>? ORDER BY seq",
                            (app, user, since)).fetchall()
    fails = []
    for ts, ok in rows:
        if ok:
            fails = []
        else:
            fails.append(ts)
    return fails[LOCK_AFTER - 1] + LOCK_FOR if len(fails) >= LOCK_AFTER else 0.0


# ------------------------------------------------------------------ accounts
def account(app: str, user: str) -> dict | None:
    """Customers are the synthetic applicants; staff are the fixed synthetic staff accounts."""
    if app in ("bank", "monitor"):
        s = (STAFF if app == "bank" else MONITORS).get(user)
        return dict(user_id=user, role=s["role"], name=s["name"]) if s else None
    from app.server import get_applicant
    from app.views import display_name
    try:
        a = get_applicant(user)
    except HTTPException:
        return None
    return dict(user_id=user, role="applicant", name=display_name(a))


# ------------------------------------------------------------------ one-time codes
def new_otp(app: str, user: str, purpose: str, body: dict | None = None) -> dict:
    code = f"{secrets.randbelow(10**6):06d}"
    cid = secrets.token_urlsafe(16)
    with store._lock:
        db().execute("INSERT INTO otps VALUES (?,?,?,?,?,?,?,?,?)",
                     (cid, app, user, purpose, _h(cid + code), time.time(), 0, 0, json.dumps(body or {})))
        db().commit()
    out = dict(challenge_id=cid, sent_to=masked_mobile(user), expires_in=OTP_TTL, tries=OTP_TRIES)
    if DEMO:
        out["demo_code"] = code  # shown as a simulated text message; no SMS is sent
    return out


def check_otp(cid: str, code: str, app: str, user: str | None, purpose: str) -> dict:
    """Returns the challenge body. Raises 400/401/410/429 with a plain reason."""
    with store._lock:
        r = db().execute("SELECT app,user_id,purpose,code_hash,created,tries,used,body FROM otps WHERE challenge_id=?",
                         (cid,)).fetchone()
        if not r:
            raise HTTPException(400, "Unknown code request")
        a, u, p, ch, created, tries, used, body = r
        if a != app or p != purpose or (user is not None and u != user):
            raise HTTPException(400, "Code request does not match")
        if used:
            raise HTTPException(410, "Code already used")
        if time.time() - created > OTP_TTL:
            raise HTTPException(410, "Code expired. Ask for a new one.")
        if tries >= OTP_TRIES:
            raise HTTPException(429, "Too many wrong codes. Ask for a new one.")
        if not hmac.compare_digest(ch, _h(cid + str(code).strip())):
            db().execute("UPDATE otps SET tries=tries+1 WHERE challenge_id=?", (cid,))
            db().commit()
            left = OTP_TRIES - tries - 1
            raise HTTPException(401, f"Wrong code. {left} tries left." if left else "Wrong code. Ask for a new one.")
        db().execute("UPDATE otps SET used=1 WHERE challenge_id=?", (cid,))
        db().commit()
    return dict(user_id=u, **json.loads(body))


# ------------------------------------------------------------------ sign-in
def start_login(app: str, user: str, password: str) -> dict:
    user = (user or "").strip().upper()
    until = locked_until(app, user)
    if until:
        raise HTTPException(423, f"Account locked after repeated failed attempts. Try again in "
                                 f"{max(1, round((until - time.time()) / 60))} min.")
    acc = account(app, user)
    if acc is None or not check_password(user, password or ""):
        _login_event(app, user, False, "password")
        raise HTTPException(401, "ID or password is not right")  # same message either way
    return new_otp(app, user, "login")


def finish_login(app: str, cid: str, code: str, response: Response) -> dict:
    try:
        ch = check_otp(cid, code, app, None, "login")
    except HTTPException as e:
        if e.status_code == 401:
            with store._lock:
                r = db().execute("SELECT user_id FROM otps WHERE challenge_id=?", (cid,)).fetchone()
            if r:
                _login_event(app, r[0], False, "code")
        raise
    user = ch["user_id"]
    if locked_until(app, user):
        raise HTTPException(423, "Account locked after repeated failed attempts")
    acc = account(app, user)
    prev = [h for h in login_history(app, user, 20) if h["ok"]]
    token = secrets.token_urlsafe(32)
    now = time.time()
    with store._lock:
        db().execute("INSERT INTO sessions VALUES (?,?,?,?,?,?,?,NULL)",
                     (_h(token), app, user, acc["role"], acc["name"], now, now))
        db().commit()
    _login_event(app, user, True, "signed_in")
    response.set_cookie(COOKIE[app], token, httponly=True, samesite="strict", path="/",
                        secure=os.getenv("SPASHTA_HTTPS") == "1", max_age=ABSOLUTE)
    if app == "bank":
        log_access(dict(user_id=user, role=acc["role"]), "sign_in")
    return dict(acc, app=app, last_sign_in=prev[0]["ts"] if prev else None, idle_seconds=IDLE[app])


def app_of(request: Request) -> str:
    a = request.headers.get("x-spashta-app") or request.query_params.get("app") or "customer"
    if a not in COOKIE:
        raise HTTPException(400, "unknown app")
    return a


def session(request: Request, app: str | None = None, required: bool = True, touch: bool = True) -> dict | None:
    """The signed-in principal. touch=False checks validity without counting as activity (live-feed heartbeats)."""
    app = app or app_of(request)
    token = request.cookies.get(COOKIE[app])
    if token:
        now = time.time()
        with store._lock:
            r = db().execute("SELECT app,user_id,role,name,created,last_seen,ended FROM sessions WHERE token_hash=?",
                             (_h(token),)).fetchone()
            if r and r[0] == app and not r[6] and now - r[5] <= IDLE[app] and now - r[4] <= ABSOLUTE:
                if touch:
                    db().execute("UPDATE sessions SET last_seen=? WHERE token_hash=?", (now, _h(token)))
                    db().commit()
                return dict(app=app, user_id=r[1], role=r[2], name=r[3], signed_in=r[4], idle_seconds=IDLE[app])
            if r and not r[6]:
                db().execute("UPDATE sessions SET ended=? WHERE token_hash=?", (now, _h(token)))
                db().commit()
    if required:
        raise HTTPException(401, "Please sign in" if not token else "Signed out after a period of no activity")
    return None


def logout(request: Request, response: Response, app: str):
    token = request.cookies.get(COOKIE[app])
    if token:
        with store._lock:
            db().execute("UPDATE sessions SET ended=? WHERE token_hash=?", (time.time(), _h(token)))
            db().commit()
    response.delete_cookie(COOKIE[app], path="/")


def active_sessions() -> list[dict]:
    now = time.time()
    with store._lock:
        rows = db().execute("SELECT app,user_id,role,created,last_seen FROM sessions WHERE ended IS NULL "
                            "ORDER BY last_seen DESC LIMIT 100").fetchall()
    return [dict(app=a, user_id=u, role=r, signed_in=c, last_seen=l) for a, u, r, c, l in rows
            if now - l <= IDLE[a] and now - c <= ABSOLUTE]


# ------------------------------------------------------------------ authorisation
def customer(request: Request, aid: str | None = None) -> dict:
    """The signed-in customer. If aid is given it must be their own."""
    p = session(request, "customer")
    if aid is not None and aid != p["user_id"]:
        raise HTTPException(403, "You can only see your own record")
    return p


def staff(request: Request, roles=("officer", "analyst", "auditor")) -> dict:
    p = session(request, "bank")
    if p["role"] not in roles:
        raise HTTPException(403, f"Needs role: {', '.join(roles)}")
    return p


def anyone(request: Request) -> dict:
    """Customer app callers get their customer session, bank console callers their staff session."""
    app = app_of(request)
    if app == "monitor":
        return session(request, "monitor")
    return customer(request) if app == "customer" else staff(request)


def view_role(p: dict, requested: str | None) -> str:
    """Disclosure level: the session's role, or a lower one a staff member asks for (to preview)."""
    if p["role"] == "applicant":
        return "applicant"
    if requested in LEVEL and LEVEL[requested] <= LEVEL[p["role"]]:
        return requested
    return p["role"]


def owns_decision(p: dict, result: dict):
    if p["role"] == "applicant" and result["decision"]["applicant_id"] != p["user_id"]:
        raise HTTPException(403, "You can only see your own record")


# ------------------------------------------------------------------ headers and CSRF
import re as _re

_HOST_OK = _re.compile(r"^[A-Za-z0-9.\-]+(:[0-9]{1,5})?$|^\[[0-9A-Fa-f:]+\](:[0-9]{1,5})?$").match
HEADERS = {
    "Content-Security-Policy": "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
                               "script-src 'self'; connect-src 'self'; frame-ancestors 'self'; base-uri 'none'; "
                               "form-action 'self'; object-src 'none'",
    "X-Frame-Options": "SAMEORIGIN",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=()",
    "Cross-Origin-Opener-Policy": "same-origin",
}


async def middleware(request: Request, call_next):
    path = request.url.path
    if path.startswith("/api/") and request.method not in ("GET", "HEAD", "OPTIONS"):
        if request.headers.get("x-spashta-app") not in COOKIE:  # custom header: blocks cross-site form posts
            from fastapi.responses import JSONResponse
            return JSONResponse({"detail": "Missing app header"}, status_code=403)
    response = await call_next(request)
    for k, v in HEADERS.items():
        response.headers.setdefault(k, v)
    host = request.headers.get("host", "")
    if host and _HOST_OK(host):  # the live feed (WebSocket) on this same host only
        response.headers["Content-Security-Policy"] = HEADERS["Content-Security-Policy"].replace(
            "connect-src 'self'", f"connect-src 'self' ws://{host} wss://{host}")
    if path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    else:  # pages, scripts, styles, copy: re-check with the server (ETag) so a new build is never stale
        response.headers.setdefault("Cache-Control", "no-cache")
    return response


# ------------------------------------------------------------------ model integrity
def model_integrity() -> dict:
    """The bank model's file hash must match its training manifest (idea from the shap branch)."""
    from loans.data import api as data_api
    meta_p = data_api.OUT / "m1_meta.json"
    onnx = data_api.OUT / "m1.onnx"
    if not meta_p.exists() or not onnx.exists():
        return dict(ok=False, reason="model files missing")
    meta = json.loads(meta_p.read_text())
    from loans.core.adapter import file_sha256
    actual = file_sha256(onnx)
    return dict(ok=actual == meta["sha256"], expected=meta["sha256"][:12], actual=actual[:12])
