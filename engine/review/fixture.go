package review

// DemoScorer is a deterministic fixture. Its outputs are synthetic test values.
type DemoScorer struct{}

func (DemoScorer) Version() string { return "synthetic-credit-fixture-v1" }

func (DemoScorer) Score(rows []int) ([]int, error) {
	scores := make([]int, len(rows))
	for i, daysPastDue := range rows {
		scores[i] = 3800
		if daysPastDue >= 61 {
			scores[i] = 7100
		}
	}
	return scores, nil
}

func DemoCase() Case {
	return Case{
		ID: "meena-loan-v1", Applicant: "Meena", LoanID: "synthetic-tradeline-01", DaysPastDue: 74,
		Schedule: []Installment{
			{DueOn: "2026-11-05", AmountPaise: 250000},
			{DueOn: "2026-12-05", AmountPaise: 250000},
		},
		Payments: []Payment{
			{ID: "statement-01", LoanID: "synthetic-tradeline-01", PaidOn: "2026-11-04", AmountPaise: 250000},
			{ID: "statement-02", LoanID: "synthetic-tradeline-01", PaidOn: "2026-12-04", AmountPaise: 250000},
		},
	}
}
