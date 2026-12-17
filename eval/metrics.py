"""Decision-level metrics. Empty denominators remain unavailable."""

from math import ceil, floor, isfinite


def error_metrics(observations, rules):
    observations = list(observations)
    result = {}
    for rule in rules:
        hits = sum(rule in truth and rule in flags for truth, flags in observations)
        injected = sum(rule in truth for truth, _ in observations)
        fired = sum(rule in flags for _, flags in observations)
        result[rule] = {
            "true_positive": hits,
            "injected": injected,
            "fired": fired,
            "precision": hits / fired if fired else None,
            "recall": hits / injected if injected else None,
        }
    return result


def percentile(values, q):
    values = sorted(values)
    if not values:
        return None
    if not all(isfinite(v) and v >= 0 for v in values):
        raise ValueError("Invalid cost observation")
    index = (len(values) - 1) * q
    return values[floor(index)] + (index % 1) * (
        values[ceil(index)] - values[floor(index)]
    )
