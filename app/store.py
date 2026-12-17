"""App state for the Spashta product server: decisions, grievance tickets, custom applicants,
re-check counters and an event feed for the live stage view.

One SQLite file (default loans/data/out/app.sqlite, override with SPASHTA_APP_DB). Everything is
synthetic demo state; delete the file to reset the app.
"""
from __future__ import annotations

import json
import os
import sqlite3
import threading
import time
from pathlib import Path

from loans.data.api import OUT

_lock = threading.RLock()

SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions (
  decision_id TEXT PRIMARY KEY, applicant_id TEXT, created REAL, kind TEXT,
  body TEXT, applicant TEXT);
CREATE INDEX IF NOT EXISTS decisions_applicant ON decisions(applicant_id, created);
CREATE TABLE IF NOT EXISTS applicants (applicant_id TEXT PRIMARY KEY, created REAL, record TEXT);
CREATE TABLE IF NOT EXISTS tickets (
  ticket_id TEXT PRIMARY KEY, created REAL, updated REAL, status TEXT, applicant_id TEXT,
  decision_id TEXT, suspect_id TEXT, body TEXT);
CREATE TABLE IF NOT EXISTS rechecks (decision_id TEXT PRIMARY KEY, used INTEGER);
CREATE TABLE IF NOT EXISTS events (seq INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, kind TEXT, body TEXT);
"""


def _path() -> Path:
    return Path(os.getenv("SPASHTA_APP_DB", OUT / "app.sqlite"))


_conn: sqlite3.Connection | None = None


def db() -> sqlite3.Connection:
    global _conn
    with _lock:
        if _conn is None:
            p = _path()
            p.parent.mkdir(parents=True, exist_ok=True)
            _conn = sqlite3.connect(p, check_same_thread=False)
            _conn.executescript(SCHEMA)
        return _conn


def reset_for_tests():
    global _conn
    with _lock:
        if _conn is not None:
            _conn.close()
        _conn = None


# ------------------------------------------------------------------ decisions
def save_decision(decision_id: str, applicant_id: str, kind: str, body: dict, applicant: dict | None):
    with _lock:
        db().execute("INSERT OR REPLACE INTO decisions VALUES (?,?,?,?,?,?)",
                     (decision_id, applicant_id, time.time(), kind, json.dumps(body),
                      json.dumps(applicant) if applicant is not None else None))
        db().commit()


def get_decision(decision_id: str) -> tuple[dict, dict | None] | None:
    with _lock:
        r = db().execute("SELECT body, applicant FROM decisions WHERE decision_id=?", (decision_id,)).fetchone()
    if not r:
        return None
    return json.loads(r[0]), (json.loads(r[1]) if r[1] else None)


def latest_decision(applicant_id: str, kind: str = "loan") -> tuple[dict, dict | None] | None:
    with _lock:
        r = db().execute("SELECT body, applicant FROM decisions WHERE applicant_id=? AND kind=? "
                         "ORDER BY created DESC LIMIT 1", (applicant_id, kind)).fetchone()
    if not r:
        return None
    return json.loads(r[0]), (json.loads(r[1]) if r[1] else None)


def recent_decisions(limit: int = 50, kind: str | None = None) -> list[dict]:
    q = "SELECT decision_id, applicant_id, created, kind, body FROM decisions"
    args: tuple = ()
    if kind:
        q += " WHERE kind=?"
        args = (kind,)
    q += " ORDER BY created DESC LIMIT ?"
    with _lock:
        rows = db().execute(q, args + (limit,)).fetchall()
    return [dict(decision_id=a, applicant_id=b, created=c, kind=k, body=json.loads(d)) for a, b, c, k, d in rows]


def count_decisions() -> dict:
    with _lock:
        rows = db().execute("SELECT kind, COUNT(*) FROM decisions GROUP BY kind").fetchall()
    return dict(rows)


# ------------------------------------------------------------------ custom applicants
def save_applicant(record: dict):
    with _lock:
        db().execute("INSERT OR REPLACE INTO applicants VALUES (?,?,?)",
                     (record["applicant_id"], time.time(), json.dumps(record)))
        db().commit()


def get_custom_applicant(applicant_id: str) -> dict | None:
    with _lock:
        r = db().execute("SELECT record FROM applicants WHERE applicant_id=?", (applicant_id,)).fetchone()
    return json.loads(r[0]) if r else None


def list_custom_applicants() -> list[dict]:
    with _lock:
        rows = db().execute("SELECT record FROM applicants ORDER BY created DESC").fetchall()
    return [json.loads(r[0]) for r in rows]


def next_custom_id() -> str:
    with _lock:
        n = db().execute("SELECT COUNT(*) FROM applicants WHERE applicant_id LIKE 'N%'").fetchone()[0]
    return f"N{n + 1:05d}"


# ------------------------------------------------------------------ tickets
def next_ticket_id() -> str:
    with _lock:
        n = db().execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
    return f"T-{n + 1:04d}"


def save_ticket(t: dict):
    with _lock:
        db().execute("INSERT OR REPLACE INTO tickets VALUES (?,?,?,?,?,?,?,?)",
                     (t["ticket_id"], t["created"], t["updated"], t["status"], t["applicant_id"],
                      t["decision_id"], t.get("suspect_id"), json.dumps(t)))
        db().commit()


def get_ticket(ticket_id: str) -> dict | None:
    with _lock:
        r = db().execute("SELECT body FROM tickets WHERE ticket_id=?", (ticket_id,)).fetchone()
    return json.loads(r[0]) if r else None


def list_tickets(status: str | None = None, applicant_id: str | None = None) -> list[dict]:
    q, args = "SELECT body FROM tickets WHERE 1=1", []
    if status:
        q += " AND status=?"
        args.append(status)
    if applicant_id:
        q += " AND applicant_id=?"
        args.append(applicant_id)
    q += " ORDER BY created DESC"
    with _lock:
        rows = db().execute(q, args).fetchall()
    return [json.loads(r[0]) for r in rows]


# ------------------------------------------------------------------ re-check budget
def use_recheck(decision_id: str, limit: int) -> tuple[bool, int]:
    """Consume one applicant re-check for this decision. Returns (allowed, remaining)."""
    with _lock:
        r = db().execute("SELECT used FROM rechecks WHERE decision_id=?", (decision_id,)).fetchone()
        used = r[0] if r else 0
        if used >= limit:
            return False, 0
        db().execute("INSERT OR REPLACE INTO rechecks VALUES (?,?)", (decision_id, used + 1))
        db().commit()
    return True, limit - used - 1


def rechecks_left(decision_id: str, limit: int) -> int:
    with _lock:
        r = db().execute("SELECT used FROM rechecks WHERE decision_id=?", (decision_id,)).fetchone()
    return max(0, limit - (r[0] if r else 0))


# ------------------------------------------------------------------ events (stage view)
_listeners: list = []  # called with each stored event (the WebSocket hub); any thread


def emit(kind: str, body: dict) -> int:
    ts = time.time()
    with _lock:
        seq = db().execute("INSERT INTO events (ts, kind, body) VALUES (?,?,?)", (ts, kind, json.dumps(body))).lastrowid
        db().commit()
    ev = dict(seq=seq, ts=ts, kind=kind, body=body)
    for fn in list(_listeners):
        try:
            fn(ev)
        except Exception:  # a listener must never break the write path
            pass
    return seq


def last_seq() -> int:
    with _lock:
        return db().execute("SELECT COALESCE(MAX(seq), 0) FROM events").fetchone()[0]


def events_of(kinds: tuple, limit: int = 500) -> list[dict]:
    q = ",".join("?" * len(kinds))
    with _lock:
        rows = db().execute(f"SELECT seq, ts, kind, body FROM events WHERE kind IN ({q}) ORDER BY seq DESC LIMIT ?",
                            (*kinds, limit)).fetchall()
    return [dict(seq=s, ts=t, kind=k, body=json.loads(b)) for s, t, k, b in reversed(rows)]


def events_since(seq: int, limit: int = 100) -> list[dict]:
    with _lock:
        rows = db().execute("SELECT seq, ts, kind, body FROM events WHERE seq>? ORDER BY seq LIMIT ?",
                            (seq, limit)).fetchall()
    return [dict(seq=s, ts=t, kind=k, body=json.loads(b)) for s, t, k, b in rows]
