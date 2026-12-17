package credit

import (
	"bytes"
	"context"
	_ "embed"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"math"
	"net/http"
	"sort"
	"strings"
	"time"
)

//go:embed bank-surrogate.json
var surrogateArtifact []byte

var ErrBankUnavailable = errors.New("simulated bank unavailable")

type BankClient struct {
	endpoint string
	client   *http.Client
}

func NewBankClient(baseURL string) *BankClient {
	return &BankClient{endpoint: strings.TrimRight(baseURL, "/") + "/v1/decision", client: &http.Client{
		Timeout:       2 * time.Second,
		CheckRedirect: func(*http.Request, []*http.Request) error { return http.ErrUseLastResponse },
	}}
}

// Profile selects a separately addressable bank policy without mutating in-flight queries.
func (b *BankClient) Profile(name string) *BankClient {
	if name == "standard" {
		return b
	}
	return &BankClient{endpoint: strings.TrimSuffix(b.endpoint, "/v1/decision") + "/v1/profiles/" + name + "/decision", client: b.client}
}

func (b *BankClient) Query(ctx context.Context, input LendingClubApplicant) (string, error) {
	body, err := json.Marshal(input)
	if err != nil {
		return "", err
	}
	req, err := http.NewRequestWithContext(ctx, http.MethodPost, b.endpoint, bytes.NewReader(body))
	if err != nil {
		return "", fmt.Errorf("%w: %v", ErrBankUnavailable, err)
	}
	req.Header.Set("Content-Type", "application/json")
	res, err := b.client.Do(req)
	if err != nil {
		return "", fmt.Errorf("%w: %v", ErrBankUnavailable, err)
	}
	defer res.Body.Close()
	reply, err := io.ReadAll(io.LimitReader(res.Body, 16))
	decision := strings.TrimSpace(string(reply))
	if err != nil || len(reply) == 16 || res.StatusCode != http.StatusOK || (decision != "yes" && decision != "no") {
		return "", fmt.Errorf("%w: invalid decision response (HTTP %d)", ErrBankUnavailable, res.StatusCode)
	}
	return decision, nil
}

type BankQuery func(context.Context, LendingClubApplicant) (string, error)

type Surrogate struct {
	Kind           string     `json:"kind"`
	Center         [5]float64 `json:"center"`
	Scale          [5]float64 `json:"scale"`
	Weights        [6]float64 `json:"weights"`
	TrainRows      int        `json:"train_rows"`
	HoldoutRows    int        `json:"holdout_rows"`
	HoldoutMatches int        `json:"holdout_matches"`
	HoldoutBankYes int        `json:"holdout_bank_yes"`
}

func EmbeddedSurrogate() (Surrogate, error) {
	var model Surrogate
	err := json.Unmarshal(surrogateArtifact, &model)
	if err != nil {
		return model, err
	}
	if model.Kind != "binary_bank_surrogate_v1" || model.HoldoutRows <= 0 {
		return model, errors.New("invalid bank surrogate")
	}
	for _, scale := range model.Scale {
		if !(scale > 0) {
			return model, errors.New("invalid surrogate feature scale")
		}
	}
	return model, nil
}

type BankTrace struct {
	Profile        string       `json:"bank_profile,omitempty"`
	ModelID        string       `json:"surrogate_version,omitempty"`
	BaselineReply  string       `json:"bank_reply"`
	LearnedReply   string       `json:"surrogate_prediction"`
	TrainRows      int          `json:"surrogate_training_queries"`
	HoldoutRows    int          `json:"holdout_queries"`
	HoldoutMatches int          `json:"holdout_matches"`
	Requests       int          `json:"live_bank_requests"`
	Probes         []BankProbe  `json:"probes"`
	Findings       BankFindings `json:"findings"`
}

type BankProbe struct {
	Code         string   `json:"code"`
	Term         int      `json:"term_months,omitempty"`
	LoanAmount   int      `json:"loan_amount_usd,omitempty"`
	DTIPercent   *float64 `json:"dti_percent,omitempty"`
	LearnedReply string   `json:"surrogate_prediction"`
	BankReply    string   `json:"bank_reply"`
}

func (m Surrogate) logit(input LendingClubApplicant) float64 {
	result := m.Weights[0]
	for i, value := range input.Features() {
		result += m.Weights[i+1] * (value - m.Center[i]) / m.Scale[i]
	}
	return result
}

func prediction(logit float64) string {
	if logit >= 0 {
		return "yes"
	}
	return "no"
}

type scenario struct {
	input LendingClubApplicant
	BankProbe
}

func candidates(input LendingClubApplicant) []scenario {
	var variants []scenario
	seen := map[LendingClubApplicant]bool{input: true}
	add := func(code string, updated LendingClubApplicant) {
		if seen[updated] {
			return
		}
		seen[updated] = true
		probe := BankProbe{Code: code}
		if updated.Term != input.Term {
			probe.Term = updated.Term
		}
		if updated.LoanAmount != input.LoanAmount {
			probe.LoanAmount = updated.LoanAmount
		}
		if updated.DTIPercent != input.DTIPercent {
			probe.DTIPercent = &updated.DTIPercent
		}
		variants = append(variants, scenario{input: updated, BankProbe: probe})
	}

	if input.Term == 60 {
		changed := input
		changed.Term = 36
		add("bank_shorter_term", changed)
	}
	for _, percent := range []int{80, 60} {
		smaller := input
		smaller.LoanAmount = max(1000, input.LoanAmount*percent/100)
		add("bank_lower_amount", smaller)
		reduced := input
		reduced.DTIPercent = math.Round(input.DTIPercent*float64(percent)) / 100
		add("bank_lower_dti", reduced)
		if input.Term == 60 {
			smaller.Term = 36
			add("bank_term_and_amount", smaller)
			reduced.Term = 36
			add("bank_term_and_dti", reduced)
		}
	}
	return variants
}

func (m Surrogate) Assess(ctx context.Context, input LendingClubApplicant, query BankQuery) (Assessment, error) {
	if err := input.Validate(); err != nil {
		return Assessment{}, err
	}
	reply, err := query(ctx, input)
	if err != nil {
		return Assessment{}, err
	}
	a := Assessment{
		Source: "simulated_bank", Decision: "bank_" + reply,
		Reasons: []Reason{}, Options: []Option{}, Rows: 1,
		Bank: &BankTrace{BaselineReply: reply, LearnedReply: prediction(m.logit(input)), TrainRows: m.TrainRows,
			HoldoutRows: m.HoldoutRows, HoldoutMatches: m.HoldoutMatches, Requests: 1, Probes: []BankProbe{}},
	}
	if reply == "yes" {
		a.Bank.Findings = bankFindings(input, *a.Bank)
		return a, nil
	}
	variants := candidates(input)
	sort.SliceStable(variants, func(i, j int) bool {
		return m.logit(variants[i].input) > m.logit(variants[j].input)
	})

	// Reserve up to one query per individual field, then test the best remaining combinations.
	used := make(map[int]bool)
	var ordered []int
	for _, code := range []string{"bank_shorter_term", "bank_lower_amount", "bank_lower_dti"} {
		for i, v := range variants {
			if v.Code == code {
				ordered = append(ordered, i)
				used[i] = true
				break
			}
		}
	}
	for i := range variants {
		if !used[i] {
			ordered = append(ordered, i)
		}
	}
	for _, i := range ordered[:min(6, len(ordered))] {
		variant := variants[i]
		answer, err := query(ctx, variant.input)
		if err != nil {
			return Assessment{}, err
		}
		variant.LearnedReply = prediction(m.logit(variant.input))
		variant.BankReply = answer
		a.Bank.Probes = append(a.Bank.Probes, variant.BankProbe)
		a.Bank.Requests++
		a.Rows++
	}
	a.Bank.Findings = bankFindings(input, *a.Bank)
	return a, nil
}
