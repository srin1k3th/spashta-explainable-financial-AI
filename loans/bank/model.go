// Package bank owns the simulated bank's private classifier.
package bank

import (
	_ "embed"
	"encoding/json"
	"errors"
	"math"

	credit "github.com/srin1k3th/k_hacks_finals/loans/core"
)

//go:embed lendingclub-model.json
var lendingClubArtifact []byte

type model struct {
	Kind    string     `json:"kind"`
	Center  [5]float64 `json:"center"`
	Scale   [5]float64 `json:"scale"`
	Weights [6]float64 `json:"weights"`
	Cutoff  int        `json:"cutoff_bps"`
	Parity  []struct {
		Input       credit.LendingClubApplicant `json:"input"`
		BasisPoints int                         `json:"basis_points"`
	} `json:"parity"`
}

func loadModel() (model, error) {
	var fitted model
	if err := json.Unmarshal(lendingClubArtifact, &fitted); err != nil {
		return fitted, err
	}
	if fitted.Kind != "lendingclub_logistic_v1" || fitted.Cutoff <= 0 || fitted.Cutoff >= 10000 {
		return fitted, errors.New("unsupported LendingClub artifact")
	}
	for _, scale := range fitted.Scale {
		if !(scale > 0) {
			return fitted, errors.New("invalid LendingClub feature scale")
		}
	}

	return fitted, nil
}

func (m model) risk(row [5]float64) int {
	logit := m.Weights[0]
	for i, value := range row {
		logit += m.Weights[i+1] * (value - m.Center[i]) / m.Scale[i]
	}
	return int(math.Round(10000 / (1 + math.Exp(-logit))))
}
