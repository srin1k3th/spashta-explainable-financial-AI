import sqlite3
import unittest

from engine.errors.detector import (
    Candidate,
    duplicate_dates,
    income_conflict,
    matched_late,
    nearest_values,
    rank_errors,
)
from engine.recourse.correction import CorrectionLedger, allow_fraud
from engine.recourse.grid import find_options, offered
from eval.metrics import error_metrics


class B2Workflows(unittest.TestCase):
    def test_evidence(self):
        self.assertTrue(matched_late(61, "a", [("a", True), ("b", False)]))
        self.assertFalse(matched_late(61, "a", [("b", True)]))
        self.assertFalse(matched_late(61, "a", [("a", False)]))
        self.assertTrue(income_conflict(310, 100))
        self.assertFalse(income_conflict(300, 100))
        self.assertEqual(duplicate_dates(["01", "01", "02"]), 2)

    def test_neighbours(self):
        rows = [{"x": i, "y": i * 2} for i in range(41)]
        self.assertEqual(len(nearest_values({"x": 0}, rows, "y", {"x": 1})), 40)

    def test_materiality(self):
        base = {"x": 8, "y": 16}
        ranked = rank_errors(
            base,
            [Candidate("rule", "x", 2, 0.5)],
            16,
            20,
            lambda r: dict(r, y=r["x"] * 2),
            lambda rows: [r["y"] for r in rows],
        )
        self.assertAlmostEqual(ranked[0].impact, 0.3)
        self.assertTrue(ranked[0].matters)
        self.assertEqual(base["x"], 8)

    def test_grid(self):
        rows_seen = []

        def scores(rows):
            rows_seen.extend(rows)
            return [row["sum"] - 2 for row in rows]

        options = find_options(
            {"x": 2, "z": 1, "s": 9},
            {"x": [1, 0], "z": [0]},
            {"s"},
            lambda r: dict(r, sum=r["x"] + r["z"]),
            scores,
            lambda row, rng: dict(row),
            seed=10,
        )
        self.assertTrue(options)
        self.assertTrue(all(o.passes == 5 and len(o.changes) <= 2 for o in options))
        self.assertTrue(all(r["s"] == 9 for r in rows_seen))
        self.assertLessEqual(len(rows_seen), 375)
        self.assertFalse(offered({"a": 2, "b": 1, "c": 3}, {"a", "b", "c"}, "a"))

    def test_auth_and_limit(self):
        self.assertFalse(allow_fraud(True, True, False, correction=True))
        ledger = CorrectionLedger(sqlite3.connect(":memory:"))
        run = lambda: ledger.correct(
            "d",
            "v",
            "v",
            {"x": 8},
            Candidate("r", "x", 2, 1),
            "document",
            dict,
            lambda rows: [-1],
        )
        for _ in range(3):
            self.assertTrue(run()["favourable"])
        with self.assertRaises(ValueError):
            run()

    def test_precision(self):
        self.assertEqual(
            error_metrics([({"r"}, {"r"}), (set(), {"r"}), ({"r"}, set())], ["r"]),
            {
                "r": {
                    "true_positive": 1,
                    "injected": 2,
                    "fired": 2,
                    "precision": 0.5,
                    "recall": 0.5,
                }
            },
        )
