package main

import (
	"context"
	"crypto/sha256"
	"encoding/json"
	"fmt"
	"math"
	"net/http"
	"sync"
	"time"

	credit "github.com/srin1k3th/k_hacks_finals/loans/core"
)

type activeBank struct {
	profile, id string
	client      *credit.BankClient
	model       credit.Surrogate
}
type trainingStatus struct {
	State   string   `json:"state"`
	Target  string   `json:"target"`
	Active  string   `json:"active"`
	Version string   `json:"version"`
	Lines   []string `json:"lines"`
}
type trainingRoom struct {
	mu     sync.Mutex
	base   *credit.BankClient
	active activeBank
	status trainingStatus
}

func modelID(profile string, m credit.Surrogate) string {
	data, _ := json.Marshal(m)
	return fmt.Sprintf("%s-%x", profile, sha256.Sum256(data))[:len(profile)+13]
}
func newRoom(base *credit.BankClient, m credit.Surrogate) *trainingRoom {
	id := modelID("standard", m)
	return &trainingRoom{base: base, active: activeBank{"standard", id, base, m}, status: trainingStatus{State: "ready", Active: "standard", Version: id, Lines: []string{"Loaded the bundled surrogate for the standard bank."}}}
}
func (t *trainingRoom) snapshot() activeBank { t.mu.Lock(); defer t.mu.Unlock(); return t.active }
func (t *trainingRoom) line(s string) {
	t.mu.Lock()
	defer t.mu.Unlock()
	t.status.Lines = append(t.status.Lines, s)
}
func (t *trainingRoom) train(profile string) {
	ctx, cancel := context.WithTimeout(context.Background(), 2*time.Minute)
	defer cancel()
	client := t.base.Profile(profile)
	model, err := credit.TrainSurrogate(ctx, client.Query, t.line)
	t.mu.Lock()
	defer t.mu.Unlock()
	if err != nil {
		t.status.State = "failed"
		t.status.Lines = append(t.status.Lines, "Training failed: "+err.Error())
		return
	}
	id := modelID(profile, model)
	t.active = activeBank{profile, id, client, model}
	t.status.Active = profile
	t.status.Version = id
	t.status.State = "ready"
	t.status.Lines = append(t.status.Lines, "Activated "+id+" for subsequent bank queries and assessments.")
}
func (t *trainingRoom) endpoints(mux *http.ServeMux) {
	mux.HandleFunc("GET /api/training", func(w http.ResponseWriter, r *http.Request) {
		t.mu.Lock()
		defer t.mu.Unlock()
		w.Header().Set("Cache-Control", "no-store")
		writeJSON(w, t.status)
	})
	mux.HandleFunc("POST /api/training", func(w http.ResponseWriter, r *http.Request) {
		var in struct {
			Profile string `json:"profile"`
		}
		if readBody(w, r, &in, 1024) != nil || (in.Profile != "standard" && in.Profile != "conservative" && in.Profile != "scorecard") {
			http.Error(w, "Unknown simulated bank", 400)
			return
		}
		t.mu.Lock()
		defer t.mu.Unlock()
		if t.base == nil {
			http.Error(w, "Simulated bank unavailable", 503)
			return
		}
		if t.status.State == "training" {
			http.Error(w, "Training already in progress", 409)
			return
		}
		t.status.State = "training"
		t.status.Target = in.Profile
		t.status.Lines = []string{"Starting training against simulated bank: " + in.Profile, "Generating distinct synthetic applications · seed 823"}
		go t.train(in.Profile)
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(202)
		json.NewEncoder(w).Encode(t.status)
	})
	mux.HandleFunc("POST /api/active-bank/decision", func(w http.ResponseWriter, r *http.Request) {
		input := credit.LendingClubApplicant{DTIPercent: math.NaN()}
		if readBody(w, r, &input, 2048) != nil || input.Validate() != nil {
			http.Error(w, "Invalid application", 400)
			return
		}
		active := t.snapshot()
		if active.client == nil {
			http.Error(w, "Bank offline", 503)
			return
		}
		answer, err := active.client.Query(r.Context(), input)
		if err != nil {
			http.Error(w, "Bank query failed", 502)
			return
		}
		w.Header().Set("Content-Type", "text/plain")
		fmt.Fprintln(w, answer)
	})
}
