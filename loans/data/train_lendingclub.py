"""Train on DePaul's LendingClub yearly samples; export coefficients, never rows."""

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import mean, pstdev

from train_credit import score

YEARS = (2014, 2015, 2016, 2017)
THRESHOLD = 0.25
SOURCE = "https://bigblue.depaul.edu/jlee141/econdata/LendingClub_LoanData/"
OUTPUT = Path(__file__).resolve().parents[1] / "core" / "lendingclub-model.json"
FEATURES = ("fico", "log_annual_income", "dti_percent", "log_loan_amount", "longer_term")
FIELDS = ("fico_range_low", "fico_range_high", "annual_inc", "dti", "loan_amnt",
          "term", "loan_status", "issue_d", "application_type")


def features(fico, income, dti, amount, term):
    return fico, math.log(income), dti, math.log(amount), int(term == 60)


def read_samples(path, year):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        missing = set(FIELDS) - set(reader.fieldnames or ())
        if missing:
            raise ValueError(f"{path}: missing fields {sorted(missing)}")
        for row in reader:
            if row["loan_status"] not in ("Fully Paid", "Charged Off") or row["application_type"].casefold() != "individual":
                continue
            if not row["issue_d"].endswith(f"-{year}"):
                continue
            try:
                low, high, income, dti, amount = (float(row[name]) for name in FIELDS[:5])
                term = int(row["term"].strip().split()[0])
            except (ValueError, IndexError):
                continue
            if not (660 <= low <= high <= 850 and 10000 <= income <= 500000 and
                    0 <= dti <= 60 and 1000 <= amount <= 40000 and term in (36, 60)):
                continue
            yield features((low + high) / 2, income, dti, amount, term), int(row["loan_status"] == "Charged Off")


def fit(rows):
    weights = [0.0] * len(rows[0][0])
    for _ in range(150):
        gradient = [0.0] * len(weights)
        for values, label in rows:
            residual = score(weights, values) - label
            for index, value in enumerate(values):
                gradient[index] += residual * value
        for index, value in enumerate(gradient):
            weights[index] -= 0.45 * (value / len(rows) + (0.002 * weights[index] if index else 0))
    return weights


def metrics(pairs):
    ordered = sorted(pairs)
    concordance = 0
    negatives_seen = 0
    TP = FP = TN = FN = 0
    i = 0
    while i < len(ordered):
        end = i + 1
        predicted = ordered[i][0]
        while end < len(ordered) and ordered[end][0] == predicted:
            end += 1
        positive = sum(label for _, label in ordered[i:end])
        negative = end - i - positive
        concordance += positive * (negatives_seen + 0.5 * negative)
        negatives_seen += negative
        if predicted >= THRESHOLD:
            TP += positive
            FP += negative
        else:
            TN += negative
            FN += positive
        i = end
    return {
        "roc_auc": round(concordance / ((TP + FN) * (FP + TN)), 6),
        "charge_off_rate": round((TP + FN) / len(pairs), 6),
        "accuracy_at_cutoff": round((TP + TN) / len(pairs), 6),
        "positive_recall_at_cutoff": round(TP / (TP + FN), 6),
        "confusion_at_cutoff": {"true_positive": TP, "false_positive": FP, "true_negative": TN, "false_negative": FN},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="DePaul samples saved as 2014.csv through 2017.csv")
    args = parser.parse_args()
    paths = {year: args.directory / f"{year}.csv" for year in YEARS}
    slices = {year: list(read_samples(path, year)) for year, path in paths.items()}
    training = [record for year in YEARS[:-1] for record in slices[year]]
    holdout = slices[YEARS[-1]]
    columns = list(zip(*(row for row, _ in training), strict=True))
    center = [mean(column) for column in columns]
    scale = [pstdev(column) for column in columns]

    def vector(row):
        return (1.0, *((value - mu) / sigma for value, mu, sigma in zip(row, center, scale, strict=True)))

    weights = fit([(vector(row), target) for row, target in training])
    parity = []
    for parameters in ((662, 30000, 35, 20000, 60), (700, 58000, 18.25, 15000, 36), (820, 140000, 7.5, 12000, 36)):
        fio, inc, dti, amount, term = parameters
        parity.append({
            "input": {"fico_score": fio, "annual_income_usd": inc, "dti_percent": dti,
                      "loan_amount_usd": amount, "term_months": term},
            "basis_points": math.floor(10000 * score(weights, vector(features(*parameters))) + 0.5),
        })
    output = {
        "kind": "lendingclub_logistic_v1",
        "source": SOURCE,
        "inputs": FEATURES,
        "target": "Charged Off versus Fully Paid among resolved individual issued loans",
        "sample_rows_by_year": {year: len(rows) for year, rows in slices.items()},
        "source_sha256": {year: hashlib.sha256(path.read_bytes()).hexdigest() for year, path in paths.items()},
        "training_rows": len(training), "holdout_rows": len(holdout), "holdout_year": YEARS[-1],
        "cutoff_bps": round(THRESHOLD * 10000),
        "center": center, "scale": scale, "weights": weights, "parity": parity,
        "held_out_metrics": metrics([(score(weights, vector(row)), target) for row, target in holdout]),
    }
    OUTPUT.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: output[key] for key in ("sample_rows_by_year", "training_rows", "holdout_rows",
                     "held_out_metrics", "parity")}, indent=2))


if __name__ == "__main__":
    main()
