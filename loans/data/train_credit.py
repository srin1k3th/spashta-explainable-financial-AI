"""Fit a three-feature logistic model on synthetic applicants and export Go weights."""
import json
import math
import random
from pathlib import Path

SEED = 673
TRAIN_ROWS = 8000
HOLDOUT_ROWS = 2000
REFERENCE = (0.0, 0.0, 0.35)
OUTPUT = Path(__file__).resolve().parents[1] / "core" / "credit-model.json"


def sigmoid(value):
    return 1 / (1 + math.exp(-value))


def samples(rng, count):
    for _ in range(count):
        score = rng.randint(500, 850)
        dpd = rng.choice((0, 0, 0, 0, 0, 12, 31, 65, 90, 120))
        income = rng.randint(18000, 150000)
        debt = round(rng.uniform(0.02, 0.55) * income)
        amount = rng.randint(40000, 700000)
        months = rng.choice((12, 24, 36, 48))
        installment = amount * 0.01 / (1 - 1.01 ** (-months))
        values = ((700 - score) / 100, min(dpd, 180) / 60, (debt + installment) / income)
        # Simulated labels are sampled probabilistically from the risk mechanism.
        logit = -2.5 + 0.85 * values[0] + 1.65 * values[1] + 2.6 * values[2]
        yield (1.0, *values), int(rng.random() < sigmoid(logit))


def score(weights, values):
    return sigmoid(sum(weight * value for weight, value in zip(weights, values)))


def main():
    rng = random.Random(SEED)
    training = list(samples(rng, TRAIN_ROWS))
    holdout = list(samples(rng, HOLDOUT_ROWS))
    weights = [0.0] * 4
    for _ in range(360):
        gradient = [0.0] * len(weights)
        for values, label in training:
            residual = score(weights, values) - label
            for index, value in enumerate(values):
                gradient[index] += residual * value
        for index, total in enumerate(gradient):
            weights[index] -= 0.6 * total / len(training)

    correct = 0
    loss = 0.0
    for values, label in holdout:
        predicted = score(weights, values)
        correct += (predicted >= 0.5) == bool(label)
        loss -= math.log(predicted if label else 1 - predicted)

    accuracy = correct / len(holdout)
    log_loss = loss / len(holdout)
    artifact = {
        "kind": "synthetic_logistic_v1",
        "seed": SEED,
        "training_rows": TRAIN_ROWS,
        "holdout_rows": HOLDOUT_ROWS,
        "holdout_accuracy": round(accuracy, 6),
        "holdout_log_loss": round(log_loss, 6),
        "intercept": round(weights[0], 12),
        "weights": [round(weight, 12) for weight in weights[1:]],
        "reference": REFERENCE,
    }
    OUTPUT.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    print(f"Synthetic holdout ({HOLDOUT_ROWS} rows): accuracy={accuracy:.3f}, log loss={log_loss:.3f}")


if __name__ == "__main__":
    main()
