import unittest

from engine.errors.detector import loan_candidates
from engine.errors.disclosure import describe_inputs, fraud_reasons
from engine.recourse.grid import find_options
from engine.recourse.recommendation import offer_target
from engine.recourse.verification import evidence_correction


class Domains(unittest.TestCase):
    def test_unmatched(self):
        candidates, notes = loan_candidates(
            {"d": 90, "i": 300, "e": 2},
            days_field="d",
            account="a",
            repayments=[("other", True)],
            income_field="i",
            credited=200,
            income_median=210,
            enquiries_field="e",
            dates=["x", "x"],
            suspicions={"duplicate": 0.8},
        )
        self.assertTrue(notes)
        self.assertEqual([(c.field, c.value) for c in candidates], [("e", 1)])

    def test_disclosure(self):
        fields = {"f": "derived", "g": "external"}
        view = describe_inputs(
            {"f": 12, "g": 92},
            fields,
            {"f": 0.1, "g": 0.4},
            {"g"},
            {"g": "high", "f": "low"},
            applicant=True,
            uncollected=["u"],
            unused=["v"],
        )
        self.assertEqual(view["sources"]["derived"], [{"field": "f", "value": "low"}])
        self.assertEqual(view["sources"]["external"][0]["share"], 0.4)
        self.assertEqual(fraud_reasons([("x", "high")], False, True), [])

    def test_offer_requires_all_rivals_and_eligibility(self):
        score = offer_target(
            "b",
            lambda rows: [{"a": 1, "b": 4, "c": 6} for _ in rows],
            lambda row: row["eligible"],
        )
        self.assertGreater(score([{"eligible": ["a", "b", "c"]}])[0], 0)
        self.assertLess(score([{"eligible": ["a", "b"]}])[0], 0)
        self.assertGreaterEqual(score([{"eligible": ["a"]}])[0], 0)

    def test_sensitive_jitter(self):
        with self.assertRaises(ValueError):
            find_options(
                {"x": 1, "s": 0},
                {"x": [2]},
                {"s"},
                dict,
                lambda rows: [-1] * len(rows),
                lambda r, rng: dict(r, s=1),
                seed=1,
            )

    def test_evidence_requires_all_matches(self):
        self.assertIsNone(
            evidence_correction("device", "f", 0, 0.7, [(None, None), ("a", "a")])
        )
        self.assertIsNotNone(
            evidence_correction("device", "f", 0, 0.7, [("a", "a"), ("b", "b")])
        )


def test_limit_cut_corrections_and_grid():
    from engine.recourse.actions import restoration_actions
    from engine.recourse.grid import find_options
    from engine.recourse.verification import device_correction, salary_credit_correction

    assert salary_credit_correction("gap", "old", "new", [], 0, 0.9) is None
    assert (
        salary_credit_correction("gap", "old", "new", [("new", 8000)], 0, 0.9).value
        == 0
    )
    assert device_correction("flag", 0, 0.8, ("a", "a"), (None, None)) is None
    choices = restoration_actions({"u": 82, "m": 1}, "u", [50, 30], "m", 3)
    options = find_options(
        {"u": 82, "m": 1},
        choices,
        set(),
        dict,
        lambda rows: [-1 if r["m"] >= 3 else 1 for r in rows],
        lambda r, rng: r,
        seed=7,
    )
    assert any(o.changes == {"m": 3} and o.passes == 5 for o in options)


def test_projection_with_zero_positive_attribution():
    from engine.errors.detector import Candidate, error_detail, rank_errors

    ranked = rank_errors(
        {"x": 3}, [Candidate("r", "x", 0, 1)], 2, 0, dict, lambda rows: [-1]
    )
    assert not ranked[0].matters
    assert error_detail(ranked[0], applicant=True) == {
        "field": "x",
        "rule": "r",
        "matters": False,
    }
    assert error_detail(ranked[0], applicant=False)["probability_after"] < 0.5
