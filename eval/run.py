"""Aggregate measured test-split JSONL. Run from repo root with python -m eval.run -h."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from .metrics import error_metrics, percentile

HEADER = (
    "Synthetic data and fixture models. Designed-for numbers are high by construction; "
    "the blind column is the honest one. Misses in red."
)


def aggregate(records, run_id):
    if not run_id:
        raise ValueError("Run ID required")
    groups = defaultdict(list)
    seen = set()
    for r in records:
        key = (r.get("domain", ""), r["model"], r["adapter"])
        identity = (*key, r["id"])
        if identity in seen:
            raise ValueError(f"Duplicate observation {identity}")
        seen.add(identity)
        groups[key].append(r)
    if not seen:
        raise ValueError("A measured cohort is required")
    output = []
    for (domain, model, adapter), group in sorted(groups.items()):
        metrics = {}

        def add(k, value, n, target=metrics):
            target[k] = {"value": value, "n": n, "run_id": run_id}

        denials = [r for r in group if r.get("denied") is True]
        errors = [
            (set(r["injected"]), set(r["fired"]))
            for r in denials
            if "injected" in r and "fired" in r
        ]
        rules = sorted(set().union(*(truth | fired for truth, fired in errors)))
        for rule, m in error_metrics(errors, rules).items():
            add(f"error.{rule}.recall", m["recall"], m["injected"])
            add(f"error.{rule}.precision", m["precision"], m["fired"])
        for key in (
            "approvable_after_correction",
            "has_option",
            "flagged",
            "steering_flagged",
            "proxy_caught",
            "prediction_correct",
            "original_prediction_correct",
            "prediction_unchanged",
        ):
            group_for_rate = (
                denials
                if key in ("approvable_after_correction", "has_option")
                else group
            )
            sample = [r[key] for r in group_for_rate if key in r]
            if sample:
                if any(type(v) is not bool for v in sample):
                    raise ValueError(f"{key} requires boolean observations")
                add(key, sum(sample) / len(sample), len(sample))
        gates = [status for r in group for status in r.get("gate", [])]
        if gates:
            for status in ("confirmed", "greyed", "hidden"):
                if any(g not in ("confirmed", "greyed", "hidden") for g in gates):
                    raise ValueError("Unknown gate status")
                add("gate." + status, gates.count(status) / len(gates), len(gates))
        for key in ("rows", "seconds"):
            sample = [r[key] for r in group if key in r]
            if sample:
                for q in (0.5, 0.95):
                    add(f"{key}.p{int(100 * q)}", percentile(sample, q), len(sample))
        output.append(
            {"domain": domain, "model": model, "adapter": adapter, "metrics": metrics}
        )
    return {"header": HEADER, "run_id": run_id, "groups": output}


def markdown(result):
    lines = [
        result["header"],
        "",
        f"Run `{result['run_id']}`",
        "",
        "| Domain | Model | Adapter | Metric | Value | n |",
        "|---|---|---|---|---:|---:|",
    ]
    for group in result["groups"]:
        for name, m in group["metrics"].items():
            value = m["value"] if m["value"] is not None else "unavailable"
            lines.append(
                f"| {group['domain']} | {group['model']} | {group['adapter']} "
                f"| {name} | {value} | {m['n']} |"
            )
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("measured_jsonl", type=Path)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--out", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    with args.measured_jsonl.open() as source:
        result = aggregate(
            (json.loads(line) for line in source if line.strip()), args.run_id
        )
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "numbers.json").write_text(
        json.dumps(result, allow_nan=False, indent=2) + "\n"
    )
    (args.out / "numbers.md").write_text(markdown(result))


if __name__ == "__main__":
    main()
