from math import log, log1p, nextafter

from engine.errors.detector import batch_scores


def binary_margin(counted_probabilities, threshold):
    """Wrap a counted adverse-class probability callback with the version's cutoff."""
    if not 0 < threshold < 1:
        raise ValueError("Invalid binary threshold")
    cutoff = log(threshold) - log1p(-threshold)

    def margins(rows):
        result = []
        for p in batch_scores(counted_probabilities, rows):
            if not 0 <= p <= 1:
                raise ValueError("Invalid adverse probability")
            p = min(nextafter(1.0, 0.0), max(nextafter(0.0, 1.0), p))
            result.append(log(p) - log1p(-p) - cutoff)
        return result

    return margins
