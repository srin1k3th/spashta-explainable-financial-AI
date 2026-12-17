"""Resolve B2 search choices from fields supplied by the product schema."""


def loan_actions(
    record,
    *,
    utilisation,
    enquiries,
    proof,
    amount,
    tenure,
    after_wait,
    upgrades,
    percent_unit,
):
    return {
        utilisation: [
            record[utilisation],
            *[pct * percent_unit / 100 for pct in (50, 30, 10)],
        ],
        enquiries: [record[enquiries], after_wait],
        proof: [record[proof], *upgrades],
        amount: [record[amount] * pct / 100 for pct in (100, 85, 70, 55, 40)],
        tenure: [record[tenure] + months for months in (0, 12, 24)],
    }


def restoration_actions(
    record, utilisation, levels, salary_regularity, after_three_months
):
    """The schema supplies the model encoding of three regular salary-credit months."""
    return {
        utilisation: [record[utilisation], *levels],
        salary_regularity: [record[salary_regularity], after_three_months],
    }
