from math import isfinite


def offer_target(requested, score_products, eligible):
    """Adapt counted per-product scores to the search's negative-is-success margin."""

    def score(rows):
        scored = list(score_products(rows))
        if len(scored) != len(rows):
            raise ValueError("Expected one product score map per row")
        margins = []
        for row, scores in zip(rows, scored):
            allowed = set(eligible(row))
            if requested not in allowed:
                margins.append(0.0)
                continue
            if not all(isfinite(scores[k]) for k in allowed):
                raise ValueError("Invalid product score")
            rivals = [scores[k] for k in allowed if k != requested]
            margins.append(max(rivals) - scores[requested] if rivals else -1.0)
        return margins

    return score
