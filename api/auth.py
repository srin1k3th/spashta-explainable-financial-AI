"""Password and simulated one-time-code sign-in for the LAN demo."""
import hashlib
import hmac
import secrets
import time
from typing import Literal

from fastapi import HTTPException, Request, Response
from pydantic import BaseModel, Field


AuthRole = Literal["monitor", "applicant", "banker", "auditor"]
ACCOUNTS = {"monitor": "monitor", "applicant": "customer", "banker": "banker", "auditor": "auditor"}
SESSION_SECONDS = 12 * 3600
RESEND_SECONDS = 15
PASSWORD_ONLY = {"banker", "monitor"}


class Credentials(BaseModel):
    account: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


class Ticket(BaseModel):
    challenge_id: str = Field(pattern=r"^[0-9a-f]{32}$")


class LoginCode(Ticket):
    code: str = Field(pattern=r"^\d{6}$")


def account_id(key, role, account=None):
    return hmac.digest(key, f"account:{role}:{account or ACCOUNTS[role]}".encode(), "sha256").hex()[:32]


def set_cookie(response, request, name, value, ttl):
    response.set_cookie(name, value, max_age=ttl, httponly=True, samesite="strict",
                        secure=request.url.scheme == "https")


def migrate_legacy_browser(demo, request, owner):
    if not demo.legacy_applicant_code:
        return
    # The old signing format proves the prior browser association. It never authenticates the new session.
    raw = request.cookies.get("spashta_owner_applicant", "")
    sid, _, sig = raw.partition(".")
    if len(sid) != 32 or not raw.isascii() or len(sig) != 64:
        return
    payload = b"applicant\0" + demo.legacy_applicant_code + b"\0" + ("owner:" + sid).encode()
    if not hmac.compare_digest(sig, hmac.new(demo.key, payload, hashlib.sha256).hexdigest()):
        return
    for case in list(demo.cases.values()):
        if case["owner"] == sid and case["status"] not in ("queued", "scoring"):
            demo.save({**case, "owner": owner}, "linked_to_signed_in_customer")
    for item in list(demo.consults.values()):
        if item["owner"] == sid:
            demo.save_consult({**item, "owner": owner}, "linked_to_signed_in_customer")
    demo.fraud.transfer_owner(sid, owner)
    demo.publish(owner=owner)


def install(app, require):
    def peer_actor(request, role):
        peer = request.client.host if request.client else "local"
        return request.app.state.demo, peer, f"spashta_login_{role}"

    def start_session(demo, request, role, account, challenge_cookie):
        owner = account_id(demo.key, role, account)
        if role == "applicant" and account == "customer":
            migrate_legacy_browser(demo, request, owner)
        expiry = int(time.time()) + SESSION_SECONDS
        token = demo.token(role, owner, expiry)
        demo.security.start(role, owner, token, expiry, previous=request.cookies.get(f"spashta_{role}"))
        response = Response(status_code=204)
        set_cookie(response, request, f"spashta_{role}", token, SESSION_SECONDS)
        response.delete_cookie(challenge_cookie)
        response.delete_cookie(f"spashta_owner_{role}")
        return response

    @app.post("/lan/{role}/login")
    async def login(role: AuthRole, body: Credentials, request: Request, response: Response):
        demo, peer, cookie = peer_actor(request, role)
        demo.security.check_lock(role, peer)
        name = body.account.strip().lower()
        if role == "applicant" and demo.applicant_email and name == demo.applicant_email:
            name = ACCOUNTS[role]
        password = demo.codes.get(role, b"") if name == ACCOUNTS[role] else b""
        if role == "applicant" and name == "customer2":
            password = demo.second_customer_code
        matches = hmac.compare_digest(body.password.encode(), password)
        if not password or not matches:
            demo.security.event(role, peer, "sign_in_failed")
            raise HTTPException(401, "Account ID or password is incorrect.")
        if role in PASSWORD_ONLY:
            return start_session(demo, request, role, name, cookie)
        attempt = secrets.token_hex(24)
        now = time.time()
        set_cookie(response, request, cookie, attempt, 180)
        return demo.challenges.start(attempt, "login", role, {"started": now, "sent": now, "resends": 0, "account": name})

    @app.post("/lan/{role}/login/resend")
    async def resend(role: AuthRole, body: Ticket, request: Request, response: Response):
        if role in PASSWORD_ONLY:
            raise HTTPException(404, "A sign-in code is not used for this screen.")
        demo, _, cookie = peer_actor(request, role)
        attempt = request.cookies.get(cookie, "")
        pending = demo.challenges.get(attempt, "login", role, body.challenge_id)
        now = time.time()
        if now - pending["sent"] < RESEND_SECONDS:
            raise HTTPException(429, "Wait 15 seconds before asking for a new code.")
        if pending["resends"] >= 2 or now - pending["started"] > 300:
            raise HTTPException(429, "Start sign-in again to get a new code.")
        set_cookie(response, request, cookie, attempt, 180)
        return demo.challenges.start(attempt, "login", role, {**pending, "sent": now, "resends": pending["resends"] + 1})

    @app.post("/lan/{role}/login/verify", status_code=204)
    async def login_verify(role: AuthRole, body: LoginCode, request: Request):
        if role in PASSWORD_ONLY:
            raise HTTPException(404, "A sign-in code is not used for this screen.")
        demo, peer, cookie = peer_actor(request, role)
        demo.security.check_lock(role, peer)
        attempt = request.cookies.get(cookie, "")
        try:
            pending = demo.challenges.verify(attempt, "login", role, body)
        except HTTPException:
            if attempt:
                demo.security.event(role, peer, "sign_in_failed")
            raise
        response = start_session(demo, request, role, pending["account"], cookie)
        demo.challenges.finish(body)
        return response

    @app.get("/lan/{role}/account")
    async def account(role: AuthRole, request: Request):
        demo, actor = require(request, role)
        is_second = role == "applicant" and actor == account_id(demo.key, role, "customer2")
        return {"account": "customer2" if is_second else ACCOUNTS[role], "role": role}
