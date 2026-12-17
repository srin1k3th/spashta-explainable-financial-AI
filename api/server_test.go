package main

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"path/filepath"
	"strings"
	"testing"

	"github.com/srin1k3th/k_hacks_finals/engine/record"
	"github.com/srin1k3th/k_hacks_finals/loans/bank"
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
	handler := routes(store, model, nil, nil)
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

	response = call(routes(store, model, nil, nil), "GET", "/api/tickets/meena-trained-v1/replay", 200)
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
	handler := routes(store, model, nil, nil)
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

func TestLendingClubDecisionAndExplanation(t *testing.T) {
	store, err := record.Open(filepath.Join(t.TempDir(), "lendingclub.sqlite"))
	if err != nil {
		t.Fatal(err)
	}
	defer store.Close()
	model, err := credit.EmbeddedModel()
	if err != nil {
		t.Fatal(err)
	}

	llm := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		var request completionRequest
		if err := json.NewDecoder(r.Body).Decode(&request); err != nil {
			t.Error(err)
		}
		facts := request.Messages[1].Content
		if !strings.Contains(facts, "simulated_bank") || !strings.Contains(facts, "bank_no") ||
			!strings.Contains(facts, "bank_shorter_term") || strings.Contains(facts, "annual_income_usd") {
			t.Errorf("unexpected LLM facts: %s", facts)
		}
		json.NewEncoder(w).Encode(map[string]any{"choices": []any{
			map[string]any{"message": map[string]string{"content": `{"reason_style":1,"plan_style":1}`}},
		}})
	}))
	defer llm.Close()
	bankHandler, err := bank.Handler()
	if err != nil {
		t.Fatal(err)
	}
	bankServer := httptest.NewServer(bankHandler)
	defer bankServer.Close()
	handler := routes(store, model, newNarrator(llm.URL, "test"), credit.NewBankClient(bankServer.URL))
	call := func(method, path string, body []byte, status int) []byte {
		t.Helper()
		response := httptest.NewRecorder()
		handler.ServeHTTP(response, httptest.NewRequest(method, path, bytes.NewReader(body)))
		if response.Code != status {
			t.Fatalf("%s: %d %s", path, response.Code, response.Body)
		}
		return response.Body.Bytes()
	}
	var a assessmentResponse
	if err := json.Unmarshal(call("GET", "/api/lendingclub/demo", nil, 200), &a); err != nil ||
		a.Assessment.Source != "simulated_bank" || a.LendingClubInput == nil ||
		a.Assessment.Bank == nil || a.Assessment.Bank.Requests != 7 || a.Assessment.Decision != "bank_no" {
		t.Fatalf("LendingClub assessment: %+v, %v", a, err)
	}
	for _, language := range []string{"en", "ta"} {
		body, err := json.Marshal(map[string]string{"token": a.Token, "language": language})
		if err != nil {
			t.Fatal(err)
		}
		var rendered narrative
		if err := json.Unmarshal(call("POST", "/api/loans/explain", body, 200), &rendered); err != nil ||
			rendered.Source != "llm" || len(rendered.Reasons) == 0 || len(rendered.Plan) == 0 {
			t.Fatalf("LendingClub wording (%s): %+v, %v", language, rendered, err)
		}
	}
	call("POST", "/api/lendingclub/assess",
		[]byte(`{"fico_score":800,"annual_income_usd":100000,"loan_amount_usd":12000,"term_months":36}`), 400)
	body := []byte(`{"fico_score":800,"annual_income_usd":100000,"dti_percent":10,"loan_amount_usd":12000,"term_months":36}`)
	if err := json.Unmarshal(call("POST", "/api/lendingclub/assess", body, 200), &a); err != nil ||
		a.Assessment.Decision != "bank_yes" {
		t.Fatalf("edited LendingClub input: %+v, %v", a, err)
	}
}
