package review

import "testing"

func TestCorrectionEvidence(t *testing.T) {
	for _, tt := range []struct {
		name        string
		change      func(*Case)
		wantReScore bool
		wantResult  string
	}{
		{"same loan, on time", func(*Case) {}, true, "threshold_passed"},
		{"wrong loan", func(c *Case) { c.Payments[0].LoanID = "other-loan" }, false, ""},
		{"missing installment", func(c *Case) { c.Payments = c.Payments[:1] }, false, ""},
		{"late installment", func(c *Case) { c.Payments[0].PaidOn = "2026-11-06" }, false, ""},
		{"same transaction twice", func(c *Case) { c.Payments[1].ID = c.Payments[0].ID }, false, ""},
		{"policy still blocks", func(c *Case) { c.PolicyBlock = "document_review" }, true, "policy_review_required"},
	} {
		t.Run(tt.name, func(t *testing.T) {
			c := DemoCase()
			tt.change(&c)
			got, err := Evaluate(c, DemoScorer{})
			if err != nil {
				t.Fatal(err)
			}
			if (got.CorrectedScore != nil) != tt.wantReScore || got.ConditionalResult != tt.wantResult {
				t.Fatalf("unexpected result: %+v", got)
			}
			if tt.wantReScore && (*got.CorrectedScore != 3800 || got.OriginalScore != 7100 || got.ModelRows != 2) {
				t.Fatalf("unexpected score or query total: %+v", got)
			}
			if !tt.wantReScore && got.ModelRows != 1 {
				t.Fatalf("unexpected score queries: %d", got.ModelRows)
			}
		})
	}
}
