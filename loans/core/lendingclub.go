package credit

import (
	"errors"
	"math"
)

type LendingClubApplicant struct {
	FICO         int     `json:"fico_score"`
	AnnualIncome int     `json:"annual_income_usd"`
	DTIPercent   float64 `json:"dti_percent"`
	LoanAmount   int     `json:"loan_amount_usd"`
	Term         int     `json:"term_months"`
}

func (a LendingClubApplicant) Validate() error {
	if a.FICO < 660 || a.FICO > 850 || a.AnnualIncome < 10000 || a.AnnualIncome > 500000 ||
		a.LoanAmount < 1000 || a.LoanAmount > 40000 || !(a.DTIPercent >= 0 && a.DTIPercent <= 60) ||
		(a.Term != 36 && a.Term != 60) {
		return errors.New("Use a FICO score of 660–850, annual income of $10,000–$500,000, DTI of 0–60%, a loan of $1,000–$40,000 and a 36- or 60-month term")
	}
	return nil
}

func (a LendingClubApplicant) Features() [5]float64 {
	longer := 0.0
	if a.Term == 60 {
		longer = 1
	}
	return [5]float64{float64(a.FICO), math.Log(float64(a.AnnualIncome)),
		a.DTIPercent, math.Log(float64(a.LoanAmount)), longer}
}

func LendingClubDemo() LendingClubApplicant {
	return LendingClubApplicant{FICO: 700, AnnualIncome: 58000, DTIPercent: 18.25, LoanAmount: 15000, Term: 60}
}
