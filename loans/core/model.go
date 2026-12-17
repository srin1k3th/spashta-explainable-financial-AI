// Package credit scores and explains the small synthetic credit model.
package credit

import (
	"crypto/sha256"
	_ "embed"
	"encoding/json"
	"errors"
	"fmt"
	"math"
	"sort"

	"github.com/srin1k3th/k_hacks_finals/engine/review"
)

//go:embed credit-model.json
var artifact []byte

type Applicant struct {
	CreditScore   int `json:"credit_score"`
	MonthlyIncome int `json:"monthly_income"`
	MonthlyDebt   int `json:"monthly_debt"`
	LoanAmount    int `json:"loan_amount"`
	TenureMonths  int `json:"tenure_months"`
	DaysPastDue   int `json:"days_past_due"`
}

func (a Applicant) validate() error {
	if a.CreditScore < 300 || a.CreditScore > 900 || a.MonthlyIncome < 1000 ||
		a.MonthlyIncome > 10000000 || a.MonthlyDebt < 0 || a.MonthlyDebt > a.MonthlyIncome ||
		a.LoanAmount < 1000 || a.LoanAmount > 10000000 || a.TenureMonths < 6 ||
		a.TenureMonths > 84 || a.DaysPastDue < 0 || a.DaysPastDue > 365 {
		return errors.New("enter a score from 300 to 900, valid rupee amounts, a tenure from 6 to 84 months, and 0 to 365 days past due")
	}
	return nil
}

func (a Applicant) obligationRatio() float64 {
	// The synthetic fixture uses a fixed monthly interest rate of 1%.
	installment := float64(a.LoanAmount) * 0.01 / (1 - math.Pow(1.01, -float64(a.TenureMonths)))
	return (float64(a.MonthlyDebt) + installment) / float64(a.MonthlyIncome)
}

func (a Applicant) features() [3]float64 {
	return [3]float64{float64(700-a.CreditScore) / 100,
		float64(min(a.DaysPastDue, 180)) / 60, a.obligationRatio()}
}

type Model struct {
	kind      string
	version   string
	intercept float64
	weights   []float64
	reference []float64
}

func EmbeddedModel() (Model, error) {
	var file struct {
		Kind      string    `json:"kind"`
		Intercept float64   `json:"intercept"`
		Weights   []float64 `json:"weights"`
		Reference []float64 `json:"reference"`
	}
	if err := json.Unmarshal(artifact, &file); err != nil {
		return Model{}, err
	}
	if file.Kind != "synthetic_logistic_v1" || len(file.Weights) != 3 || len(file.Reference) != 3 {
		return Model{}, errors.New("unsupported credit model artifact")
	}
	hash := sha256.Sum256(artifact)
	return Model{kind: file.Kind, version: fmt.Sprintf("%s-%x", file.Kind, hash), intercept: file.Intercept,
		weights: file.Weights, reference: file.Reference}, nil
}

func (m Model) risk(row [3]float64) int {
	logit := m.intercept
	for i, value := range row {
		logit += m.weights[i] * value
	}
	return int(math.Round(10000 / (1 + math.Exp(-logit))))
}

// scopedScorer adapts the same trained model to the existing DPD evidence rule.
type scopedScorer struct {
	model     Model
	applicant Applicant
}

func (s scopedScorer) Version() string { return s.model.version }

func (s scopedScorer) Score(days []int) ([]int, error) {
	scores := make([]int, len(days))
	for i, day := range days {
		applicant := s.applicant
		applicant.DaysPastDue = day
		scores[i] = s.model.risk(applicant.features())
	}
	return scores, nil
}

type Reason struct {
	Code              string `json:"code"`
	RiskDifferenceBPS int    `json:"risk_difference_bps"`
}

type Option struct {
	Code             string   `json:"code"`
	Target           int      `json:"target_rupees,omitempty"`
	TargetUSD        int      `json:"target_usd,omitempty"`
	TargetDTIPercent *float64 `json:"target_dti_percent,omitempty"`
	RiskBPS          int      `json:"simulated_risk_bps"`
	Outcome          string   `json:"conditional_outcome"`
}

type Assessment struct {
	Source   string        `json:"model_source,omitempty"`
	Review   review.Result `json:"review"`
	Decision string        `json:"decision"`
	Reasons  []Reason      `json:"tested_reasons"`
	Options  []Option      `json:"tested_improvement_options"`
	Rows     int           `json:"model_rows"`
}

func Demo() (review.Case, Applicant) {
	c := review.DemoCase()
	c.ID = "meena-trained-v1"
	return c, Applicant{CreditScore: 645, MonthlyIncome: 42000, MonthlyDebt: 10000,
		LoanAmount: 230000, TenureMonths: 24, DaysPastDue: c.DaysPastDue}
}

func (m Model) Assess(c review.Case, applicant Applicant) (Assessment, error) {
	if err := applicant.validate(); err != nil {
		return Assessment{}, err
	}
	c.DaysPastDue = applicant.DaysPastDue
	result, err := review.Evaluate(c, scopedScorer{model: m, applicant: applicant})
	if err != nil {
		return Assessment{}, err
	}
	outcome := "threshold_passed"
	switch {
	case result.OriginalScore >= result.Threshold:
		outcome = "declined"
	case c.PolicyBlock != "":
		outcome = "policy_review_required"
	}
	a := Assessment{Review: result, Decision: outcome, Reasons: []Reason{}, Options: []Option{}, Rows: result.ModelRows}
	if outcome != "declined" {
		return a, nil
	}

	baseline := applicant.features()
	scores := map[[3]float64]int{baseline: result.OriginalScore}
	if result.CorrectedScore != nil {
		corrected := applicant
		corrected.DaysPastDue = 0
		scores[corrected.features()] = *result.CorrectedScore
	}
	score := func(row [3]float64) int {
		if risk, found := scores[row]; found {
			return risk
		}
		risk := m.risk(row)
		scores[row] = risk
		a.Rows++
		return risk
	}

	// Compare each feature independently against its fixed demo reference.
	for i, code := range []string{"credit_score", "late_payment", "monthly_obligations"} {
		row := baseline
		row[i] = m.reference[i]
		if delta := result.OriginalScore - score(row); delta >= 100 {
			a.Reasons = append(a.Reasons, Reason{Code: code, RiskDifferenceBPS: delta})
		}
	}
	sort.SliceStable(a.Reasons, func(i, j int) bool {
		return a.Reasons[i].RiskDifferenceBPS > a.Reasons[j].RiskDifferenceBPS
	})

	addOption := func(code string, target, risk int) {
		if risk >= result.OriginalScore {
			return
		}
		outcome := "threshold_still_failed"
		if risk < result.Threshold {
			outcome = "threshold_passed"
			if c.PolicyBlock != "" {
				outcome = "policy_review_required"
			}
		}
		a.Options = append(a.Options, Option{Code: code, Target: target, RiskBPS: risk, Outcome: outcome})
	}
	if result.CorrectedScore != nil {
		addOption("dispute_credit_entry", 0, *result.CorrectedScore)
	}
	smallerLoan := applicant
	smallerLoan.LoanAmount = max(1000, applicant.LoanAmount*4/5)
	addOption("lower_loan_amount", smallerLoan.LoanAmount, score(smallerLoan.features()))
	if applicant.MonthlyDebt > 0 {
		lowerDebt := applicant
		lowerDebt.MonthlyDebt = applicant.MonthlyDebt * 4 / 5
		addOption("lower_monthly_debt", lowerDebt.MonthlyDebt, score(lowerDebt.features()))
	}
	return a, nil
}
