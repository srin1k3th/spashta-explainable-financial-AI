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
	mux.HandleFunc("POST /v1/decision", func(w http.ResponseWriter, r *http.Request) {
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
		if fitted.risk(input.Features()) < fitted.Cutoff {
			answer = "yes\n"
		}
		io.WriteString(w, answer)
	})
	return mux, nil
}
