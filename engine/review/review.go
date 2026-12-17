// Package review evaluates the synthetic credit correction flow.
package review

import (
	"fmt"
	"time"
)

const ApprovalThreshold = 5000

type Installment struct {
	DueOn       string
	AmountPaise int
}

type Payment struct {
	ID          string
	LoanID      string
	PaidOn      string
	AmountPaise int
}

type Case struct {
	ID          string
	Applicant   string
	LoanID      string
	DaysPastDue int
	Schedule    []Installment
	Payments    []Payment
	PolicyBlock string
}

// Scorer returns denial risk in basis points. One entry is one evaluated row.
type Scorer interface {
	Version() string
	Score(daysPastDue []int) ([]int, error)
}

type Result struct {
	ModelVersion      string   `json:"model_version"`
	RuleVersion       string   `json:"rule_version"`
	OriginalScore     int      `json:"original_score_bps"`
	CorrectedScore    *int     `json:"corrected_score_bps,omitempty"`
	Threshold         int      `json:"threshold_bps"`
	EvidenceStatus    string   `json:"evidence_status"`
	MatchedPaymentIDs []string `json:"matched_payment_ids"`
	TestedDirection   string   `json:"tested_direction,omitempty"`
	ConditionalResult string   `json:"conditional_result,omitempty"`
	ModelRows         int      `json:"model_rows"`
}

func Evaluate(c Case, scorer Scorer) (Result, error) {
	if c.DaysPastDue < 0 || scorer.Version() == "" {
		return Result{}, fmt.Errorf("invalid scored input or scorer version")
	}

	result := Result{
		ModelVersion:      scorer.Version(),
		RuleVersion:       "same-loan-payments-v1",
		Threshold:         ApprovalThreshold,
		EvidenceStatus:    "insufficient_evidence",
		MatchedPaymentIDs: []string{},
	}
	rows := []int{c.DaysPastDue}
	if c.DaysPastDue < 61 {
		result.EvidenceStatus = "rule_not_triggered"
	} else if matches, ok := matchPayments(c); ok {
		result.MatchedPaymentIDs = matches
		result.EvidenceStatus = "proposed_correction_supported"
		rows = append(rows, 0)
	}

	scores, err := scorer.Score(rows)
	if err != nil {
		return Result{}, fmt.Errorf("score review: %w", err)
	}
	if len(scores) != len(rows) {
		return Result{}, fmt.Errorf("scorer returned %d scores for %d rows", len(scores), len(rows))
	}
	for _, score := range scores {
		if score < 0 || score > 10000 {
			return Result{}, fmt.Errorf("scorer returned an out-of-range risk")
		}
	}

	result.ModelRows = len(rows)
	result.OriginalScore = scores[0]
	if len(scores) == 2 {
		corrected := scores[1]
		result.CorrectedScore = &corrected
		switch {
		case corrected < scores[0]:
			result.TestedDirection = "lower_risk_after_correction"
		case corrected > scores[0]:
			result.TestedDirection = "higher_risk_after_correction"
		default:
			result.TestedDirection = "unchanged_risk_after_correction"
		}
		switch {
		case corrected >= result.Threshold:
			result.ConditionalResult = "threshold_still_failed"
		case c.PolicyBlock != "":
			result.ConditionalResult = "policy_review_required"
		default:
			result.ConditionalResult = "threshold_passed"
		}
	}
	return result, nil
}

func matchPayments(c Case) ([]string, bool) {
	if c.LoanID == "" || len(c.Schedule) == 0 {
		return nil, false
	}

	payments := make(map[string]Payment)
	for _, payment := range c.Payments {
		if payment.LoanID != c.LoanID {
			continue
		}
		if _, err := time.Parse(time.DateOnly, payment.PaidOn); err != nil || payment.ID == "" {
			return nil, false
		}
		if _, exists := payments[payment.ID]; exists {
			return nil, false
		}
		payments[payment.ID] = payment
	}

	var matches []string
	previousDue := ""
	for _, installment := range c.Schedule {
		_, err := time.Parse(time.DateOnly, installment.DueOn)
		if err != nil || installment.DueOn <= previousDue || installment.AmountPaise <= 0 {
			return nil, false
		}
		match := ""
		for id, payment := range payments {
			if payment.PaidOn > previousDue && payment.PaidOn <= installment.DueOn &&
				payment.AmountPaise == installment.AmountPaise {
				if match != "" {
					return nil, false // Ambiguous matches require human review.
				}
				match = id
			}
		}
		if match == "" {
			return nil, false
		}
		matches = append(matches, match)
		delete(payments, match)
		previousDue = installment.DueOn
	}
	return matches, true
}
