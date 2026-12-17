"""Generate test applications and learn from a simulated bank's Yes/No responses."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import random
from statistics import mean, pstdev
import urllib.request

from train_credit import score
from train_lendingclub import features, fit

SEED = 823
TRAIN_ROWS = 1000
HOLDOUT_ROWS = 250
OUTPUT = Path(__file__).resolve().parents[1] / "core" / "bank-surrogate.json"


def cohort():
    rng = random.Random(SEED)
    rows = set()
    while len(rows) < TRAIN_ROWS + HOLDOUT_ROWS:
        row = (rng.randint(660, 820), rng.randrange(20000, 151000, 1000),
               rng.randint(0, 5000) / 100, rng.randrange(1000, 40001, 250), rng.choice((36, 60)))
        if row not in rows:
            rows.add(row)
            yield dict(zip(("fico_score", "annual_income_usd", "dti_percent", "loan_amount_usd", "term_months"), row))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bank-url", default="http://127.0.0.1:8766", help="base URL of the simulated bank")
    parser.add_argument("--labels", type=Path, help="optional output for the generated test cohort and replies")
    args = parser.parse_args()

    def query(row):
        request = urllib.request.Request(
            args.bank_url.rstrip("/") + "/v1/decision", data=json.dumps(row).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=5) as response:
            reply = response.read(32).decode().strip()
        if reply not in ("yes", "no"):
            raise ValueError("expected only a binary bank response")
        return row, reply

    with ThreadPoolExecutor(max_workers=8) as executor:
        labelled = list(executor.map(query, cohort()))

    split = [(features(*row.values()), int(reply == "yes")) for row, reply in labelled]
    train, holdout = split[:TRAIN_ROWS], split[TRAIN_ROWS:]
    columns = list(zip(*(row for row, _ in train), strict=True))
    center = [mean(column) for column in columns]
    scale = [pstdev(column) for column in columns]

    def vector(row):
        return (1.0, *((value - mu) / sigma for value, mu, sigma in zip(row, center, scale, strict=True)))

    weights = fit([(vector(row), target) for row, target in train])
    matches = sum((score(weights, vector(row)) >= 0.5) == bool(target) for row, target in holdout)
    yes_holdout = sum(target for _, target in holdout)
    artifact = {
        "kind": "binary_bank_surrogate_v1", "seed": SEED, "train_rows": TRAIN_ROWS,
        "holdout_rows": HOLDOUT_ROWS, "holdout_matches": matches, "holdout_bank_yes": yes_holdout,
        "center": center, "scale": scale, "weights": weights,
    }
    OUTPUT.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    if args.labels:
        with args.labels.open("w", encoding="utf-8") as out:
            for row, reply in labelled:
                out.write(json.dumps({"application": row, "bank_reply": reply}) + "\n")
    print(f"Sent {len(labelled)} applications. Held-out agreement: {matches}/{HOLDOUT_ROWS}; bank Yes: {yes_holdout}.")


if __name__ == "__main__":
    main()
