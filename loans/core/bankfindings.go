package credit

import (
	"math"
	"sort"
)

// BankFindings summarizes the observed test responses for this exact application.
type BankFindings struct {
	Kind      string               `json:"kind"`
	Original  LendingClubApplicant `json:"original_application"`
	Successes []BankProbe          `json:"minimal_yes_scenarios"`
	Unchanged []BankProbe          `json:"single_changes_still_no"`
	Principal *MonthlyPrincipal    `json:"monthly_principal_only,omitempty"`
}

type MonthlyPrincipal struct {
	BeforeCents int `json:"before_cents"`
	AfterCents  int `json:"after_cents"`
}

func bankFindings(input LendingClubApplicant, trace BankTrace) BankFindings {
	out := BankFindings{Kind: "bank_yes", Original: input, Successes: []BankProbe{}, Unchanged: []BankProbe{}}
	if trace.BaselineReply == "yes" {
		return out
	}

	seenNo := make(map[string]bool)
	for _, probe := range trace.Probes {
		if probe.BankReply == "yes" {
			if !dominated(probe, trace.Probes) {
				out.Successes = append(out.Successes, probe)
			}
		} else if probe.changeCount() == 1 && !seenNo[probe.Code] {
			out.Unchanged = append(out.Unchanged, probe)
			seenNo[probe.Code] = true
		}
	}
	sort.SliceStable(out.Successes, func(i, j int) bool {
		return out.Successes[i].changeCount() < out.Successes[j].changeCount()
	})

	out.Kind = "no_flip"
	if len(out.Successes) == 0 {
		return out
	}
	primary := out.Successes[0]
	out.Kind = "single_change"
	if primary.changeCount() > 1 {
		out.Kind = "combined_change"
	}
	if primary.Term != 0 {
		amount := input.LoanAmount
		if primary.LoanAmount != 0 {
			amount = primary.LoanAmount
		}
		out.Principal = &MonthlyPrincipal{
			BeforeCents: int(math.Round(float64(input.LoanAmount) * 100 / float64(input.Term))),
			AfterCents:  int(math.Round(float64(amount) * 100 / float64(primary.Term))),
		}
	}
	return out
}

func (p BankProbe) changeCount() int {
	count := 0
	if p.Term != 0 {
		count++
	}
	if p.LoanAmount != 0 {
		count++
	}
	if p.DTIPercent != nil {
		count++
	}
	return count
}

// An observed Yes makes another Yes redundant if it changes a subset of its
// fields and makes an equal or smaller reduction in every shared field.
func dominated(candidate BankProbe, probes []BankProbe) bool {
	for _, other := range probes {
		if other.BankReply != "yes" || other.changeCount() == 0 {
			continue
		}
		if other.Term != 0 && (candidate.Term == 0 || other.Term < candidate.Term) {
			continue
		}
		if other.LoanAmount != 0 && (candidate.LoanAmount == 0 || other.LoanAmount < candidate.LoanAmount) {
			continue
		}
		if other.DTIPercent != nil && (candidate.DTIPercent == nil || *other.DTIPercent < *candidate.DTIPercent) {
			continue
		}
		if other.changeCount() < candidate.changeCount() || other.Term > candidate.Term ||
			other.LoanAmount > candidate.LoanAmount ||
			(other.DTIPercent != nil && *other.DTIPercent > *candidate.DTIPercent) {
			return true
		}
	}
	return false
}
