package main

import (
	"database/sql"
	"embed"
	"encoding/json"
	"errors"
	"flag"
	"io/fs"
	"log"
	"net/http"
	"os"
	"reflect"
	"time"

	"github.com/srin1k3th/k_hacks_finals/engine/record"
	"github.com/srin1k3th/k_hacks_finals/engine/review"
	credit "github.com/srin1k3th/k_hacks_finals/loans/core"
)

//go:embed web
var assets embed.FS

type savedDecision struct {
	Case       review.Case        `json:"case"`
	Result     review.Result      `json:"result"`
	Assessment *credit.Assessment `json:"assessment,omitempty"`
	Input      *credit.Applicant  `json:"credit_input,omitempty"`
	RecordedAt time.Time          `json:"recorded_at"`
}

type ticketResponse struct {
	Ticket string `json:"ticket"`
	Hash   string `json:"audit_hash"`
}

type replayResponse struct {
	ticketResponse
	Matches bool          `json:"matches"`
	Result  review.Result `json:"result"`
}

func main() {
	addr := flag.String("addr", "127.0.0.1:8080", "local demo listen address")
	path := flag.String("db", "spashta-demo.sqlite", "path to the demo database")
	llmURL := flag.String("llm-url", os.Getenv("SPASHTA_LLM_URL"), "OpenAI-compatible LLM base URL (including /v1)")
	llmModel := flag.String("llm-model", os.Getenv("SPASHTA_LLM_MODEL"), "LLM model identifier")
	bankURL := flag.String("bank-url", "http://127.0.0.1:8766", "base URL of the simulated bank")
	flag.Parse()
	model, err := credit.EmbeddedModel()
	if err != nil {
		log.Fatal(err)
	}

	store, err := record.Open(*path)
	if err != nil {
		log.Fatal(err)
	}
	defer store.Close()

	server := &http.Server{
		Addr:              *addr,
		Handler:           routes(store, model, newNarrator(*llmURL, *llmModel), credit.NewBankClient(*bankURL)),
		ReadHeaderTimeout: 5 * time.Second,
		ReadTimeout:       10 * time.Second,
		WriteTimeout:      25 * time.Second,
	}
	log.Printf("Spashta synthetic demo at http://%s", *addr)
	if err := server.ListenAndServe(); !errors.Is(err, http.ErrServerClosed) {
		log.Print(err)
	}
}

func routes(store *record.Store, model credit.Model, llm *narrator, bank *credit.BankClient) http.Handler {
	mux := http.NewServeMux()
	web, err := fs.Sub(assets, "web")
	if err != nil {
		panic(err)
	}
	mux.Handle("GET /", http.FileServerFS(web))
	assessmentEndpoints(mux, model, llm, bank)
	mux.HandleFunc("POST /api/demo/grievance", func(w http.ResponseWriter, r *http.Request) {
		c, input := credit.Demo()
		entry, err := store.GetVerified(r.Context(), c.ID)
		if err == nil {
			writeJSON(w, ticketResponse{Ticket: entry.Ticket, Hash: entry.Hash})
			return
		}
		if !errors.Is(err, sql.ErrNoRows) {
			fail(w, err)
			return
		}

		assessment, err := model.Assess(c, input)
		if err != nil {
			fail(w, err)
			return
		}
		body, err := json.Marshal(savedDecision{Case: c, Result: assessment.Review, Assessment: &assessment, Input: &input, RecordedAt: time.Now().UTC()})
		if err != nil {
			fail(w, err)
			return
		}
		entry, err = store.Append(r.Context(), c.ID, body)
		if err != nil {
			fail(w, err)
			return
		}
		writeJSON(w, ticketResponse{Ticket: entry.Ticket, Hash: entry.Hash})
	})
	mux.HandleFunc("GET /api/tickets/{ticket}/replay", func(w http.ResponseWriter, r *http.Request) {
		entry, err := store.GetVerified(r.Context(), r.PathValue("ticket"))
		if errors.Is(err, sql.ErrNoRows) {
			http.NotFound(w, r)
			return
		}
		if err != nil {
			fail(w, err)
			return
		}
		var saved savedDecision
		if err := json.Unmarshal(entry.Body, &saved); err != nil {
			fail(w, err)
			return
		}
		var result review.Result
		matchesAssessment := true
		if saved.Input != nil {
			var assessment credit.Assessment
			assessment, err = model.Assess(saved.Case, *saved.Input)
			result = assessment.Review
			matchesAssessment = saved.Assessment == nil || reflect.DeepEqual(*saved.Assessment, assessment)
		} else {
			result, err = review.Evaluate(saved.Case, review.DemoScorer{})
		}
		if err != nil {
			fail(w, err)
			return
		}
		if saved.Result.ModelVersion != result.ModelVersion {
			http.Error(w, "Recorded model version unavailable", http.StatusConflict)
			return
		}
		writeJSON(w, replayResponse{
			ticketResponse: ticketResponse{Ticket: entry.Ticket, Hash: entry.Hash},
			Matches:        matchesAssessment && reflect.DeepEqual(saved.Result, result),
			Result:         result,
		})
	})
	return http.NewCrossOriginProtection().Handler(mux)
}

func writeJSON(w http.ResponseWriter, body any) {
	w.Header().Set("Content-Type", "application/json")
	w.Header().Set("Cache-Control", "no-store")
	if err := json.NewEncoder(w).Encode(body); err != nil {
		log.Printf("write response: %v", err)
	}
}

func fail(w http.ResponseWriter, err error) {
	log.Print(err)
	http.Error(w, "Unable to complete the demo request", http.StatusInternalServerError)
}
