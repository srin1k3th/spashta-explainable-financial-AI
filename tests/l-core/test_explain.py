"""Pass checks: explain() returns contract-valid decision objects."""
import json
from pathlib import Path

import numpy as np

from helpers import interaction_stub, random_rows
from loans.core.attribution import build_reference
from loans.core.contract import validate_decision
from loans.core.counted import CountedSocket
from loans.core.explain import Engine

MOCKS = Path(__file__).resolve().parents[2] / "loans" / "core" / "mocks"


def _engine():
    sock = CountedSocket(interaction_stub())
    pool = random_rows(5000, seed=11)
    z = sock.score(pool, decision_id="setup")
    thr = float(np.quantile(z, 0.55))
    return Engine(sock, pool, thr, model_name="STUB", model_label="stub", seed=7), pool


def test_explained_denials_validate():
    eng, pool = _engine()
    n = 0
    for i, x in enumerate(pool[:200]):
        if eng.score(x) < eng.threshold:
            continue
        d = eng.explain(x, applicant_id=f"A{i}")
        assert validate_decision(d) == [], validate_decision(d)
        assert d["outcome"] == "denied"
        assert d["error_suspects"] == [] and d["fix"] is None and d["correction_packet"] is None
        assert d["rows_by_step"]["gate"] <= 400
        n += 1
        if n == 5:
            break
    assert n == 5


def test_explain_from_applicant_record():
    eng, _ = _engine()
    applicant = json.loads((MOCKS / "applicant_meena.json").read_text(encoding="utf-8"))
    d = eng.explain_applicant(applicant)
    assert validate_decision(d) == []
    assert d["applicant_id"] == "P-MEENA"
