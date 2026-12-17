"""Evaluate the demo against held-out synthetic records. Run after data generation."""
from collections import Counter
import json

from app.loan_demo import discrepancies
from loans.data.api import iter_applicants, load_labels, load_split


def evaluate():
    ids = set(load_split("test").applicant_id)
    expected = set()
    for label in load_labels().itertuples():
        if label.applicant_id in ids:
            expected.add((label.applicant_id, label.tradeline_id, label.error_type))
    mapping = {"late_payment": "stale_dpd", "loan_closed": "closed_but_open",
               "card_balance": "wrong_outstanding"}
    found = {(a["applicant_id"], f["line"]["tradeline_id"], mapping[f["rule"]])
             for a in iter_applicants() if a["applicant_id"] in ids for f in discrepancies(a)}
    counts = {k: Counter(x[2] for x in rows) for k, rows in
              (("tp", expected & found), ("fp", found - expected), ("fn", expected - found))}
    return {"split": "synthetic test", "applicants": len(ids),
            "by_rule": {rule: {k: c[rule] for k,c in counts.items()} for rule in mapping.values()},
            "precision": len(expected & found)/len(found) if found else None,
            "recall": len(expected & found)/len(expected) if expected else None}


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2))
