from engine.errors.detector import Candidate


def evidence_correction(rule, field, corrected, suspicion, evidence_pairs):
    """Use trusted matched identifiers for a device reset or reclassified credit."""
    evidence_pairs = tuple(evidence_pairs)
    if evidence_pairs and all(
        left not in (None, "") and left == right for left, right in evidence_pairs
    ):
        return Candidate(rule, field, corrected, suspicion)
    return None


def device_correction(field, corrected, suspicion, sim_pair, number_pair):
    return evidence_correction(
        "device_identity", field, corrected, suspicion, (sim_pair, number_pair)
    )


def salary_credit_correction(
    field, previous_employer, current_employer, payroll_entries, corrected, suspicion
):
    """Entries are consented salary credits from the window covered by the disputed field."""
    if (
        not previous_employer
        or not current_employer
        or previous_employer == current_employer
    ):
        return None
    if any(
        payer == current_employer and amount > 0 for payer, amount in payroll_entries
    ):
        return Candidate("payroll_source_changed", field, corrected, suspicion)
    return None
