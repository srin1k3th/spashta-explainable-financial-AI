"""Role session lifetime, access history and separate legacy browser identity."""
import hashlib
import time

from fastapi import HTTPException

IDLE_SECONDS = {"applicant": 600, "banker": 900, "monitor": 86400, "auditor": 900}


class Security:
    def __init__(self, db):
        self.db = db
        db.executescript("""
            CREATE TABLE IF NOT EXISTS demo_session (
                role TEXT, token TEXT PRIMARY KEY, actor TEXT, started REAL, seen REAL,
                expires REAL, revoked INTEGER NOT NULL DEFAULT 0
            );
            CREATE TABLE IF NOT EXISTS demo_access (
                at REAL, role TEXT, actor TEXT, action TEXT, target TEXT
            );
            CREATE INDEX IF NOT EXISTS demo_access_actor ON demo_access(role, actor, at);
        """)

    @staticmethod
    def token_hash(token):
        return hashlib.sha256(token.encode()).hexdigest()

    def event(self, role, actor, action, target=""):
        with self.db:
            self.db.execute("INSERT INTO demo_access VALUES (?, ?, ?, ?, ?)",
                            (time.time(), role, actor, action, target))

    def check_lock(self, role, peer):
        failures = self.db.execute(
            "SELECT count(*) FROM demo_access WHERE role=? AND actor=? AND action='sign_in_failed' AND at>?",
            (role, peer, time.time() - 900),
        ).fetchone()[0]
        if failures >= 5:
            raise HTTPException(429, "Too many failed sign-ins. Try again in 15 minutes.")

    def start(self, role, actor, token, expiry, previous=None):
        now = time.time()
        with self.db:
            if previous:
                self.db.execute("UPDATE demo_session SET revoked=1 WHERE token=?", (self.token_hash(previous),))
            self.db.execute("DELETE FROM demo_session WHERE expires<?", (now - 86400,))
            self.db.execute("INSERT INTO demo_session VALUES (?, ?, ?, ?, ?, ?, 0)",
                            (role, self.token_hash(token), actor, now, now, expiry))
        self.event(role, actor, "signed_in")

    def verify(self, token, role, actor, expiry, touch=False, legacy=False):
        hashed = self.token_hash(token)
        row = self.db.execute("SELECT seen, revoked FROM demo_session WHERE role=? AND token=?",
                              (role, hashed)).fetchone()
        now = time.time()
        if row is None and legacy:
            self.start(role, actor, token, expiry)
            return True
        if row is None or row[1] or row[0] + IDLE_SECONDS[role] <= now or expiry <= now:
            return False
        if touch and row[0] < now - 10:
            with self.db:
                self.db.execute("UPDATE demo_session SET seen=? WHERE token=?", (now, hashed))
        return True

    def revoke(self, token, role, actor):
        with self.db:
            self.db.execute("UPDATE demo_session SET revoked=1 WHERE token=?", (self.token_hash(token),))
        self.event(role, actor, "signed_out")

    def history(self, role, actor):
        return [dict(at=at, action=action) for at, action in self.db.execute(
            "SELECT at, action FROM demo_access WHERE role=? AND actor=? "
            "AND action IN ('signed_in','signed_out') ORDER BY rowid DESC LIMIT 5", (role, actor),
        )]

    def overview(self):
        now = time.time()
        return dict(
            history=[dict(at=at, role=role, actor=actor[:8], action=action, target=target)
                     for at, role, actor, action, target in self.db.execute(
                         "SELECT * FROM demo_access ORDER BY rowid DESC LIMIT 100"
                     )],
            sessions=[dict(role=role, actor=actor[:8], started=started, active_at=seen)
                      for role, actor, started, seen in self.db.execute(
                          "SELECT role, actor, started, seen FROM demo_session WHERE revoked=0 AND expires>?", (now,)
                      ) if seen + IDLE_SECONDS[role] > now],
            idle_seconds=IDLE_SECONDS,
        )
