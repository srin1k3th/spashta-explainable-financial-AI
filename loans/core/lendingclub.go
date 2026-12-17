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

//go:embed lendingclub-model.json
var lendingClubArtifact []byte

type LendingClubApplicant struct {
	FICO         int     `json:"fico_score"`
	AnnualIncome int     `json:"annual_income_usd"`
	DTIPercent   float64 `json:"dti_percent"`
	LoanAmount   int     `json:"loan_amount_usd"`
	Term         int     `json:"term_months"`
}

func (a LendingClubApplicant) validate() error {
	if a.FICO < 660 || a.FICO > 850 || a.AnnualIncome < 10000 || a.AnnualIncome > 500000 ||
		a.LoanAmount < 1000 || a.LoanAmount > 40000 || !(a.DTIPercent >= 0 && a.DTIPercent <= 60) ||
		(a.Term != 36 && a.Term != 60) {
		return errors.New("Use a FICO score of 660–850, annual income of $10,000–$500,000, DTI of 0–60%, a loan of $1,000–$40,000 and a 36- or 60-month term")
	}
	return nil
}

func (a LendingClubApplicant) features() [5]float64 {
	longer := 0.0
	if a.Term == 60 {
		longer = 1
	}
	return [5]float64{float64(a.FICO), math.Log(float64(a.AnnualIncome)),
		a.DTIPercent, math.Log(float64(a.LoanAmount)), longer}
}

type LendingClubModel struct {
	Kind    string     `json:"kind"`
	Center  [5]float64 `json:"center"`
	Scale   [5]float64 `json:"scale"`
	Weights [6]float64 `json:"weights"`
	Cutoff  int        `json:"cutoff_bps"`
	Parity  []struct {
		Input       LendingClubApplicant `json:"input"`
		BasisPoints int                  `json:"basis_points"`
	} `json:"parity"`
	version string
}

func EmbeddedLendingClub() (LendingClubModel, error) {
	var model LendingClubModel
	if err := json.Unmarshal(lendingClubArtifact, &model); err != nil {
		return model, err
	}
	if model.Kind != "lendingclub_logistic_v1" || model.Cutoff <= 0 || model.Cutoff >= 10000 {
		return model, errors.New("unsupported LendingClub artifact")
	}
	for _, scale := range model.Scale {
		if !(scale > 0) {
			return model, errors.New("invalid LendingClub feature scale")
		}
	}
	model.version = fmt.Sprintf("%s-%x", model.Kind, sha256.Sum256(lendingClubArtifact))
	return model, nil
}

func LendingClubDemo() LendingClubApplicant {
	return LendingClubApplicant{FICO: 662, AnnualIncome: 30000, DTIPercent: 35, LoanAmount: 20000, Term: 60}
}

func (m LendingClubModel) risk(row [5]float64) int {
	logit := m.Weights[0]
	for i, value := range row {
		logit += m.Weights[i+1] * (value - m.Center[i]) / m.Scale[i]
	}
	return int(math.Round(10000 / (1 + math.Exp(-logit))))
}

func (m LendingClubModel) Assess(input LendingClubApplicant) (Assessment, error) {
	if err := input.validate(); err != nil {
		return Assessment{}, err
	}
	features := input.features()
	baseline := m.risk(features)
	a := Assessment{
		Source: "lendingclub", Decision: "below_demo_cutoff", Reasons: []Reason{}, Options: []Option{}, Rows: 1,
		Review: review.Result{ModelVersion: m.version, OriginalScore: baseline, Threshold: m.Cutoff,
			EvidenceStatus: "not_applicable", MatchedPaymentIDs: []string{}, ModelRows: 1},
	}
	if baseline < m.Cutoff {
		return a, nil
	}
	a.Decision = "simulated_decline"

	cache := map[[5]float64]int{features: baseline}
	rescore := func(row [5]float64) int {
		if risk, found := cache[row]; found {
			return risk
		}
		risk := m.risk(row)
		cache[row] = risk
		a.Rows++
		return risk
	}
	addReason := func(row [5]float64, code string) {
		if delta := baseline - rescore(row); delta >= 100 {
			a.Reasons = append(a.Reasons, Reason{Code: code, RiskDifferenceBPS: delta})
		}
	}
	for i, code := range []string{"lc_fico", "lc_income", "lc_dti", "lc_loan_amount"} {
		row := features
		row[i] = m.Center[i]
		addReason(row, code)
	}
	if input.Term == 60 {
		shorter := input
		shorter.Term = 36
		addReason(shorter.features(), "lc_term")
	}
	sort.SliceStable(a.Reasons, func(i, j int) bool {
		return a.Reasons[i].RiskDifferenceBPS > a.Reasons[j].RiskDifferenceBPS
	})
	if len(a.Reasons) > 3 {
		a.Reasons = a.Reasons[:3]
	}

	addOption := func(change LendingClubApplicant, option Option) {
		option.RiskBPS = rescore(change.features())
		if option.RiskBPS >= baseline {
			return
		}
		option.Outcome = "lc_cutoff_still_exceeded"
		if option.RiskBPS < m.Cutoff {
			option.Outcome = "lc_below_cutoff"
		}
		a.Options = append(a.Options, option)
	}
	smaller := input
	smaller.LoanAmount = max(1000, input.LoanAmount*4/5)
	addOption(smaller, Option{Code: "lc_lower_amount", TargetUSD: smaller.LoanAmount})
	lowerDebt := input
	lowerDebt.DTIPercent = math.Round(input.DTIPercent*80) / 100
	addOption(lowerDebt, Option{Code: "lc_lower_dti", TargetDTIPercent: &lowerDebt.DTIPercent})
	return a, nil
}
