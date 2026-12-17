"""loans/1.0 read-only access to seeded local data."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3

import pandas as pd

from loans.core.schema import load_schema

OUT = Path(__file__).with_name("out")
DB = OUT / "data.sqlite"
SIZES = dict(train=40000, test=10000, calib=5000, refpool=5000)


def _open():
    return closing(sqlite3.connect(DB.resolve().as_uri() + "?mode=ro", uri=True))


def load_split(name: str) -> pd.DataFrame:
    if name not in SIZES:
        raise ValueError(f"Unknown split {name!r}")
    with _open() as db:
        query = 'SELECT * FROM rows WHERE split=? ORDER BY applicant_id'
        frame = pd.read_sql_query(query, db, params=(name,))
    return frame[load_schema().input_names + ["applicant_id", "gender", "default"]]


def get_applicant(applicant_id: str) -> dict:
    with _open() as db:
        row = db.execute("SELECT record FROM applicants WHERE applicant_id=?", (applicant_id,)).fetchone()
    if row is None:
        raise KeyError(applicant_id)
    return json.loads(row[0])


def iter_applicants():
    with _open() as db:
        for record, in db.execute("SELECT record FROM applicants ORDER BY applicant_id"):
            yield json.loads(record)


def load_labels() -> pd.DataFrame:
    with _open() as db:
        return pd.read_sql_query("SELECT * FROM labels ORDER BY applicant_id", db)
