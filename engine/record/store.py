import hashlib
import json
import sqlite3


def connect(path):
    db = sqlite3.connect(path)
    db.execute("CREATE TABLE IF NOT EXISTS event(session, subject, action, payload, previous, digest)")
    return db


def digest(previous, values):
    return hashlib.sha256(json.dumps([previous,*values],ensure_ascii=False).encode()).hexdigest()


def append(db, session, subject, action, payload):
    previous = db.execute("SELECT digest FROM event ORDER BY rowid DESC LIMIT 1").fetchone()
    prev = previous[0] if previous else ""
    values = [session,subject,action,json.dumps(payload,sort_keys=True)]
    record = digest(prev,values)
    db.execute("INSERT INTO event VALUES (?,?,?,?,?,?)",(*values,prev,record))
    return record


def audit(db):
    prev = ""
    events = []
    intact = True
    for session,subject,action,payload,parent,record in db.execute("SELECT * FROM event ORDER BY rowid"):
        intact &= parent==prev and record==digest(parent,[session,subject,action,payload])
        prev = record
        events.append(dict(subject=subject,action=action,payload=json.loads(payload),digest=record))
    return dict(intact=intact,events=events)
