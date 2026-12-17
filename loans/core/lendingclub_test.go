package credit

import (
	"math"
	"testing"
)

func TestLendingClubAssessment(t *testing.T) {
	model, err := EmbeddedLendingClub()
	if err != nil {
		t.Fatal(err)
	}
	input := LendingClubDemo()
	a, err := model.Assess(input)
	if err != nil {
		t.Fatal(err)
	}
	if a.Source != "lendingclub" || a.Decision != "simulated_decline" ||
		a.Review.Threshold != 2500 || len(a.Reasons) == 0 || len(a.Options) == 0 {
		t.Fatalf("unexpected LendingClub demo: %+v", a)
	}
	if a.Review.CorrectedScore != nil || len(a.Review.MatchedPaymentIDs) != 0 {
		t.Fatal("LendingClub assessment contains unsupported bureau correction")
	}
	for _, option := range a.Options {
		if option.RiskBPS >= a.Review.OriginalScore || option.Target != 0 {
			t.Fatalf("invalid LendingClub what-if: %+v", option)
		}
	}
	input.DTIPercent = math.NaN()
	if _, err := model.Assess(input); err == nil {
		t.Fatal("accepted missing or invalid debt-to-income ratio")
	}
}

func TestLendingClubPythonParity(t *testing.T) {
	model, err := EmbeddedLendingClub()
	if err != nil {
		t.Fatal(err)
	}
	if len(model.Parity) < 3 {
		t.Fatal("training export must contain parity cases")
	}
	for _, example := range model.Parity {
		result, err := model.Assess(example.Input)
		if err != nil || result.Review.OriginalScore != example.BasisPoints {
			t.Fatalf("Go/Risk artifact mismatch: %v got %d, want %d, %v",
				example.Input, result.Review.OriginalScore, example.BasisPoints, err)
		}
	}
}
