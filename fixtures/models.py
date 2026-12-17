"""Seeded, reduced-size v0 fixtures. Each feature is on a zero-to-one scale."""
import json
from pathlib import Path
import numpy as np
from scipy.special import expit
from sklearn.linear_model import LogisticRegression

CASES = json.loads(Path(__file__).with_name("cases.json").read_text())


def fixture(case):
    rng = np.random.default_rng(17)
    train = rng.random((40000, 5))
    target = train @ case["weights"] + case["bias"]
    model = LogisticRegression().fit(train, rng.binomial(1, expit(target)))
    def score(rows):
        base = model.decision_function(rows)
        if "products" in case:
            return np.column_stack((base + 0.9*(rows[:,4] >= .5),
                                    np.full(len(rows), .08), np.zeros(len(rows)),
                                    np.full(len(rows), -.8)))
        return base
    return score, rng.random((5000, 5))
