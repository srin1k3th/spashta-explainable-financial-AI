package bank

import (
	"encoding/json"
	"io"
	"math"
	"net/http"

	credit "github.com/srin1k3th/k_hacks_finals/loans/core"
)

func Handler() (http.Handler, error) {
	fitted, err := loadModel()
	if err != nil {
		return nil, err
	}
	mux := http.NewServeMux()
	decide := func(w http.ResponseWriter, r *http.Request) {
		dec := json.NewDecoder(http.MaxBytesReader(w, r.Body, 2048))
		dec.DisallowUnknownFields()
		input := credit.LendingClubApplicant{DTIPercent: math.NaN()}
		if err := dec.Decode(&input); err != nil || dec.Decode(new(any)) != io.EOF || input.Validate() != nil {
			http.Error(w, "invalid simulation application", http.StatusBadRequest)
			return
		}
		w.Header().Set("Content-Type", "text/plain; charset=utf-8")
		w.Header().Set("Cache-Control", "no-store")
		answer := "no\n"
		approved := fitted.risk(input.Features()) < fitted.Cutoff
		switch r.PathValue("profile") {
		case "", "standard":
		case "conservative":
			approved = fitted.risk(input.Features()) < 1500
		case "scorecard":
			approved = input.FICO >= 695 && input.DTIPercent <= 32 && float64(input.LoanAmount)/float64(input.AnnualIncome) <= 0.35
		default:
			http.Error(w, "unknown bank profile", http.StatusNotFound)
			return
		}
		if approved {
			answer = "yes\n"
		}
		io.WriteString(w, answer)
	}
	mux.HandleFunc("POST /v1/decision", decide)
	mux.HandleFunc("POST /v1/profiles/{profile}/decision", decide)
	return mux, nil
}
