package credit

import (
	"testing"

	"github.com/srin1k3th/k_hacks_finals/engine/review"
)

func TestTrainedModelAndTestedOptions(t *testing.T) {
	model, err := EmbeddedModel()
	if err != nil {
		t.Fatal(err)
	}
	caseData, applicant := Demo()
	got, err := model.Assess(caseData, applicant)
	if err != nil {
		t.Fatal(err)
	}
	if got.Decision != "declined" || got.Review.CorrectedScore == nil ||
		*got.Review.CorrectedScore >= got.Review.Threshold {
		t.Fatalf("unexpected demo result: %+v", got)
	}
	if len(got.Reasons) < 1 || got.Reasons[0].Code != "late_payment" {
		t.Fatalf("expected late payment as strongest tested reason: %+v", got.Reasons)
	}
	if len(got.Options) < 2 || got.Options[0].Code != "dispute_credit_entry" {
		t.Fatalf("missing correction or alternative: %+v", got.Options)
	}
	for _, option := range got.Options {
		if option.RiskBPS >= got.Review.OriginalScore {
			t.Fatalf("option did not improve the score: %+v", option)
		}
	}

	plainCase := review.Case{DaysPastDue: applicant.DaysPastDue, PolicyBlock: "document_review"}
	plain, err := model.Assess(plainCase, applicant)
	if err != nil {
		t.Fatal(err)
	}
	for _, option := range plain.Options {
		if option.Code == "dispute_credit_entry" || option.Outcome == "threshold_passed" {
			t.Fatalf("missing evidence or policy bypass: %+v", option)
		}
	}
}

func TestModelValidationAndAffordability(t *testing.T) {
	model, err := EmbeddedModel()
	if err != nil {
		t.Fatal(err)
	}
	_, applicant := Demo()
	reduced := applicant
	reduced.LoanAmount = applicant.LoanAmount * 4 / 5
	if reduced.obligationRatio() >= applicant.obligationRatio() {
		t.Fatal("lower amount did not recompute obligations")
	}
	applicant.MonthlyIncome = 0
	if _, err := model.Assess(review.Case{}, applicant); err == nil {
		t.Fatal("zero income accepted")
	}
}
