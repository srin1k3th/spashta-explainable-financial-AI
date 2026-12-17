package main

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"path/filepath"
	"testing"

	"github.com/srin1k3th/k_hacks_finals/engine/record"
	credit "github.com/srin1k3th/k_hacks_finals/loans/core"
)

func TestDemoFlow(t *testing.T) {
	path := filepath.Join(t.TempDir(), "demo.sqlite")
	store, err := record.Open(path)
	if err != nil {
		t.Fatal(err)
	}
	model, err := credit.EmbeddedModel()
	if err != nil {
		t.Fatal(err)
	}
	handler := routes(store, model, nil)
	call := func(handler http.Handler, method, path string, code int) *httptest.ResponseRecorder {
		t.Helper()
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, httptest.NewRequest(method, path, nil))
		if response.Code != code {
			t.Fatalf("%s %s: got %d, want %d: %s", method, path, response.Code, code, response.Body)
		}
		return response
	}

	call(handler, "GET", "/", 200)
	call(handler, "GET", "/api/demo", 200)
	call(handler, "GET", "/api/tickets/meena-trained-v1/replay", 404)
	response := call(handler, "POST", "/api/demo/grievance", 200)
	var ticket ticketResponse
	if err := json.Unmarshal(response.Body.Bytes(), &ticket); err != nil || ticket.Ticket != "meena-trained-v1" {
		t.Fatalf("ticket: %+v, %v", ticket, err)
	}
	retry := call(handler, "POST", "/api/demo/grievance", 200)
	if retry.Body.String() != response.Body.String() {
		t.Fatal("retry changed the ticket response")
	}
	if err := store.Close(); err != nil {
		t.Fatal(err)
	}
	store, err = record.Open(path)
	if err != nil {
		t.Fatal(err)
	}
	defer store.Close()

	response = call(routes(store, model, nil), "GET", "/api/tickets/meena-trained-v1/replay", 200)
	var replay replayResponse
	if err := json.Unmarshal(response.Body.Bytes(), &replay); err != nil || !replay.Matches || replay.Hash != ticket.Hash {
		t.Fatalf("replay: %+v, %v", replay, err)
	}
}

func TestSyntheticInputAndSignedExplanation(t *testing.T) {
	store, err := record.Open(filepath.Join(t.TempDir(), "decisions.sqlite"))
	if err != nil {
		t.Fatal(err)
	}
	defer store.Close()
	model, err := credit.EmbeddedModel()
	if err != nil {
		t.Fatal(err)
	}
	handler := routes(store, model, nil)
	post := func(path string, data any, want int) []byte {
		t.Helper()
		body, err := json.Marshal(data)
		if err != nil {
			t.Fatal(err)
		}
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, httptest.NewRequest("POST", path, bytes.NewReader(body)))
		if response.Code != want {
			t.Fatalf("%s: %d %s", path, response.Code, response.Body)
		}
		return response.Body.Bytes()
	}
	_, applicant := credit.Demo()
	var a assessmentResponse
	if err := json.Unmarshal(post("/api/loans/assess", applicant, 200), &a); err != nil ||
		a.Assessment.Decision != "declined" || a.Assessment.Review.CorrectedScore != nil {
		t.Fatalf("custom assessment: %+v, err %v", a, err)
	}
	if a.Token == "" {
		t.Fatal("missing explanation token")
	}
	token := a.Token
	post("/api/loans/explain", map[string]string{"token": "AA" + token[2:], "language": "en"}, 400)
	var explanation narrative
	if err := json.Unmarshal(post("/api/loans/explain", map[string]string{"token": token, "language": "en"}, 200), &explanation); err != nil ||
		explanation.Source != "template" || len(explanation.Plan) == 0 || len(explanation.Reasons) == 0 {
		t.Fatalf("fallback explanation: %+v, err %v", explanation, err)
	}
	applicant.MonthlyIncome = 0
	post("/api/loans/assess", applicant, 400)
}
