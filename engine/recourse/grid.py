"""Bounded search. Score returns adverse margins, with negative meaning success."""

from dataclasses import dataclass
from itertools import combinations, product
from random import Random

from engine.errors.detector import batch_scores


@dataclass
class Option:
    changes: dict
    margin: float
    passes: int

    @property
    def fragile(self):
        return self.passes < 5


def offered(scores, eligible, requested):
    """Strict first place. A tied offer needs an explicit model tie-break."""
    if requested not in eligible:
        return False
    return all(scores[requested] > scores[k] for k in eligible if k != requested)


def find_options(record, actions, sensitive, derive, score, jitter, *, seed):
    """actions is the schema-resolved mapping of actionable fields to allowed values."""
    protected = set(sensitive)
    if protected.intersection(actions) or set(actions) - record.keys():
        raise ValueError("Invalid actionable field")
    choices = {
        k: [v for v in dict.fromkeys(vs) if v != record[k]] for k, vs in actions.items()
    }
    spent = 0

    def materialize(changes):
        row = derive({**record, **changes})
        if any(row[k] != record[k] for k in protected):
            raise ValueError("Sensitive field changed")
        return row

    def assess(changes):
        nonlocal spent
        if spent + len(changes) > 360:
            raise ValueError("Schema exceeds recourse grid budget")
        spent += len(changes)
        margins = batch_scores(score, [materialize(c) for c in changes])
        return list(zip(changes, margins))

    singles = [{k: v} for k, values in choices.items() for v in values]
    if len(actions) > 6:
        evaluated = assess(singles)
        if evaluated:
            best, _ = min(evaluated, key=lambda item: item[1])
            evaluated += assess(
                [{**best, **s} for s in singles if best.keys().isdisjoint(s)]
            )
    else:
        pairs = [
            {a: va, b: vb}
            for a, b in combinations(choices, 2)
            for va, vb in product(choices[a], choices[b])
        ]
        evaluated = assess(singles + pairs)

    successful = sorted(
        ((c, m) for c, m in evaluated if m < 0),
        key=lambda item: (len(item[0]), item[1]),
    )
    selected = []
    seen = set()
    for changes, margin in successful:
        fields = frozenset(changes)
        if fields not in seen:
            selected.append((changes, margin))
            seen.add(fields)
        if len(selected) == 3:
            break

    rng = Random(seed)
    trials = []
    for changes, _ in selected:
        for _ in range(5):
            noisy = jitter({**record, **changes}, rng)
            trials.append(materialize(noisy))
    margins = batch_scores(score, trials)
    return [
        Option(changes, margin, sum(m < 0 for m in margins[i * 5 : i * 5 + 5]))
        for i, (changes, margin) in enumerate(selected)
    ]


def applicant_options(options, display_range):
    return [
        {
            "changes": {k: display_range(k, v) for k, v in o.changes.items()},
            "fragile": o.fragile,
        }
        for o in options
    ]
