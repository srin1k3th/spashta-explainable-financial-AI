"""Correction tickets. Supply a dedicated sqlite connection per worker."""

import json

from engine.errors.detector import batch_scores


def allow_fraud(confirmed, authenticated, stepped_up, *, correction=False):
    return (
        confirmed is True
        and authenticated is True
        and (not correction or stepped_up is True)
    )


class CorrectionLedger:
    def __init__(self, connection):
        self.connection = connection
        connection.execute("""CREATE TABLE IF NOT EXISTS b2_corrections (
            decision TEXT, attempt INTEGER, ticket TEXT NOT NULL, PRIMARY KEY(decision, attempt))""")

    def correct(
        self,
        decision,
        original_version,
        scoring_version,
        record,
        candidate,
        route,
        derive,
        score,
        *,
        fraud=False,
        authorization=(False, False, False),
    ):
        """Trusted caller supplies original record, detected candidate and bound scorer."""
        if fraud and not allow_fraud(*authorization, correction=True):
            raise PermissionError("Additional authentication required")
        if original_version != scoring_version or candidate.field not in record:
            raise ValueError("Invalid correction or model version")
        with self.connection:
            self.connection.execute("BEGIN IMMEDIATE")
            (count,) = self.connection.execute(
                "SELECT count(*) FROM b2_corrections WHERE decision=?", (decision,)
            ).fetchone()
            if count >= 3:
                raise ValueError("Correction limit reached")
            corrected = derive({**record, candidate.field: candidate.value})
            (margin,) = batch_scores(score, [corrected])
            ticket = {
                "decision": decision,
                "model": original_version,
                "attempt": count + 1,
                "field": candidate.field,
                "before": record[candidate.field],
                "after": candidate.value,
                "route": route,
                "margin": margin,
                "favourable": bool(margin < 0),
            }
            self.connection.execute(
                "INSERT INTO b2_corrections VALUES (?, ?, ?)",
                (decision, count + 1, json.dumps(ticket, allow_nan=False)),
            )
        return ticket
