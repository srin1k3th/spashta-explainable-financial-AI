package credit

import (
	"context"
	"errors"
	"fmt"
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestBankQueriesAndObservedFlip(t *testing.T) {
	surrogate, err := EmbeddedSurrogate()
	if err != nil {
		t.Fatal(err)
	}
	input := LendingClubDemo()
	var requests []LendingClubApplicant
	query := func(_ context.Context, row LendingClubApplicant) (string, error) {
		requests = append(requests, row)
		if row.Term == 36 && row.LoanAmount == input.LoanAmount && row.DTIPercent == input.DTIPercent {
			return "yes", nil
		}
		return "no", nil
	}

	result, err := surrogate.Assess(context.Background(), input, query)
	if err != nil {
		t.Fatal(err)
	}
	if result.Decision != "bank_no" || result.Bank.BaselineReply != "no" ||
		result.Bank.Requests != len(requests) || len(requests) != 7 || requests[0] != input ||
		result.Bank.HoldoutMatches != 244 {
		t.Fatalf("unexpected observed result: %+v", result)
	}
	for _, row := range requests {
		if row.FICO != input.FICO || row.AnnualIncome != input.AnnualIncome {
			t.Fatalf("changed an input outside the permitted scenarios: %+v", row)
		}
	}
	for _, p := range result.Bank.Probes {
		if p.Code == "bank_shorter_term" && p.BankReply == "yes" {
			return
		}
	}
	t.Fatal("confirmed term flip was omitted")
}

func TestBankYesSkipsProbes(t *testing.T) {
	surrogate, err := EmbeddedSurrogate()
	if err != nil {
		t.Fatal(err)
	}
	calls := 0
	result, err := surrogate.Assess(context.Background(), LendingClubDemo(), func(context.Context, LendingClubApplicant) (string, error) {
		calls++
		return "yes", nil
	})
	if err != nil || calls != 1 || result.Decision != "bank_yes" || len(result.Bank.Probes) != 0 {
		t.Fatalf("unexpected positive result: %+v calls=%d err=%v", result, calls, err)
	}
}

func TestNonBinaryResponsesAreErrors(t *testing.T) {
	for _, status := range []int{200, 429, 500} {
		t.Run(fmt.Sprint(status), func(t *testing.T) {
			service := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, _ *http.Request) {
				w.WriteHeader(status)
				fmt.Fprint(w, `{"decision":"no","score":0.9}`)
			}))
			defer service.Close()
			_, err := NewBankClient(service.URL).Query(context.Background(), LendingClubDemo())
			if !errors.Is(err, ErrBankUnavailable) {
				t.Fatalf("invalid response or outage was accepted: %v", err)
			}
		})
	}
}
