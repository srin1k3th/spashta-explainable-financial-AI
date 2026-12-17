package credit

import "testing"

func TestBankFindingsHideRedundantChanges(t *testing.T) {
	input := LendingClubDemo()
	dti := 10.95
	trace := BankTrace{BaselineReply: "no", Probes: []BankProbe{
		{Code: "bank_term_and_amount", Term: 36, LoanAmount: 9000, BankReply: "yes"},
		{Code: "bank_shorter_term", Term: 36, BankReply: "yes"},
		{Code: "bank_lower_amount", LoanAmount: 9000, BankReply: "no"},
		{Code: "bank_lower_dti", DTIPercent: &dti, BankReply: "no"},
		{Code: "bank_term_and_dti", Term: 36, DTIPercent: &dti, BankReply: "yes"},
	}}
	got := bankFindings(input, trace)
	if got.Kind != "single_change" || len(got.Successes) != 1 || got.Successes[0].Term != 36 || len(got.Unchanged) != 2 {
		t.Fatalf("unexpected evidence: %+v", got)
	}
	if got.Principal == nil || got.Principal.BeforeCents != 25000 || got.Principal.AfterCents != 41667 {
		t.Fatalf("unexpected principal comparison: %+v", got.Principal)
	}
}

func TestBankFindingsPreserveDifferentTradeoffs(t *testing.T) {
	input := LendingClubDemo()
	trace := BankTrace{BaselineReply: "no", Probes: []BankProbe{
		{Code: "bank_term_and_amount", Term: 36, LoanAmount: 12000, BankReply: "yes"},
		{Code: "bank_lower_amount", LoanAmount: 9000, BankReply: "yes"},
	}}
	got := bankFindings(input, trace)
	if len(got.Successes) != 2 || got.Successes[0].LoanAmount != 9000 || got.Principal != nil {
		t.Fatalf("two genuinely different options are expected: %+v", got)
	}
	trace.Probes[1].BankReply = "no"
	got = bankFindings(input, trace)
	if got.Kind != "combined_change" || got.Principal == nil {
		t.Fatalf("combined option was lost: %+v", got)
	}
	trace.Probes[0].BankReply = "no"
	got = bankFindings(input, trace)
	if got.Kind != "no_flip" || len(got.Successes) != 0 || got.Principal != nil {
		t.Fatalf("failed probes were treated as improvements: %+v", got)
	}
}
