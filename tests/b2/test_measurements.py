from engine.recourse.actions import loan_actions
from eval.run import aggregate, markdown


def test_action_resolution():
    row = {"u": 80, "e": 5, "p": "basic", "a": 10000, "t": 24}
    grid = loan_actions(
        row,
        utilisation="u",
        enquiries="e",
        proof="p",
        amount="a",
        tenure="t",
        after_wait=0,
        upgrades=["statement"],
        percent_unit=100,
    )
    assert grid["u"] == [80, 50, 30, 10]
    assert grid["a"] == [10000, 8500, 7000, 5500, 4000]
    assert grid["t"] == [24, 36, 48]


def test_measurement_scopes():
    rows = [
        {
            "id": str(i),
            "model": "X",
            "adapter": "local",
            "denied": True,
            "injected": ["late"],
            "fired": ["late"] if i else [],
            "rows": cost,
            "seconds": 0.1,
            "has_option": bool(i),
        }
        for i, cost in enumerate([2, 4])
    ]
    result = aggregate(rows, "unit")
    metrics = result["groups"][0]["metrics"]
    assert metrics["error.late.recall"]["value"] == 0.5
    assert metrics["rows.p50"]["value"] == 3
    assert metrics["has_option"]["n"] == 2
    assert "unit" in markdown(result)


def test_counted_binary_recourse():
    from engine.recourse.grid import applicant_options, find_options
    from engine.recourse.targets import binary_margin

    calls = []

    def counted(rows):
        calls.append(len(rows))
        return [0.25 if r["ratio"] <= 0.5 else 0.8 for r in rows]

    def derive(r):
        return dict(r, ratio=r["load"] / r["total"])

    result = find_options(
        {"load": 80, "total": 100},
        {"load": [80, 50, 30]},
        set(),
        derive,
        binary_margin(counted, 0.5),
        lambda r, rng: r,
        seed=4,
    )
    assert calls == [2, 5]
    assert applicant_options(result, lambda k, v: "lower band") == [
        {"changes": {"load": "lower band"}, "fragile": False}
    ]


def test_ticket_failure_rolls_back_and_auth_precedes_score():
    import sqlite3

    import pytest

    from engine.errors.detector import Candidate
    from engine.recourse.correction import CorrectionLedger

    db = sqlite3.connect(":memory:")
    ledger = CorrectionLedger(db)
    args = (
        "one",
        "fixed",
        "fixed",
        {"f": 0},
        Candidate("r", "f", 1, 1),
        "review",
        dict,
    )
    with pytest.raises(PermissionError):
        ledger.correct(*args, lambda rows: pytest.fail(), fraud=True)
    with pytest.raises(ValueError):
        ledger.correct(*args, lambda rows: [])
    assert ledger.correct(*args, lambda rows: [-1])["attempt"] == 1


def test_cli_repeatable(tmp_path):
    import json
    import subprocess
    import sys

    source = tmp_path / "observations.jsonl"
    source.write_text(
        json.dumps(
            {
                "id": "unit",
                "model": "unit",
                "adapter": "double",
                "denied": True,
                "fired": ["r"],
                "injected": [],
            }
        )
        + "\n"
    )
    command = [
        sys.executable,
        "-m",
        "eval.run",
        str(source),
        "--run-id",
        "unit",
        "--out",
        str(tmp_path),
    ]
    subprocess.run(command, check=True)
    first = [(tmp_path / name).read_bytes() for name in ("numbers.json", "numbers.md")]
    subprocess.run(command, check=True)
    assert first == [
        (tmp_path / name).read_bytes() for name in ("numbers.json", "numbers.md")
    ]
