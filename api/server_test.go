package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"path/filepath"
	"testing"

	"github.com/srin1k3th/k_hacks_finals/engine/record"
	"github.com/srin1k3th/k_hacks_finals/engine/review"
)

func TestDemoFlow(t *testing.T) {
	path := filepath.Join(t.TempDir(), "demo.sqlite")
	store, err := record.Open(path)
	if err != nil {
		t.Fatal(err)
	}
	scorer := review.DemoScorer{}
	handler := routes(store, scorer)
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
	call(handler, "GET", "/api/tickets/meena-loan-v1/replay", 404)
	response := call(handler, "POST", "/api/demo/grievance", 200)
	var ticket ticketResponse
	if err := json.Unmarshal(response.Body.Bytes(), &ticket); err != nil || ticket.Ticket != "meena-loan-v1" {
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

	response = call(routes(store, scorer), "GET", "/api/tickets/meena-loan-v1/replay", 200)
	var replay replayResponse
	if err := json.Unmarshal(response.Body.Bytes(), &replay); err != nil || !replay.Matches || replay.Hash != ticket.Hash {
		t.Fatalf("replay: %+v, %v", replay, err)
	}
}
