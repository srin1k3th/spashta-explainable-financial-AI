package bank

import (
	"bytes"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"testing"
)

func TestBankReplyContainsOnlyBinaryDecision(t *testing.T) {
	handler, err := Handler()
	if err != nil {
		t.Fatal(err)
	}
	model, err := loadModel()
	if err != nil {
		t.Fatal(err)
	}
	for _, sample := range model.Parity {
		body, err := json.Marshal(sample.Input)
		if err != nil {
			t.Fatal(err)
		}
		res := httptest.NewRecorder()
		handler.ServeHTTP(res, httptest.NewRequest(http.MethodPost, "/v1/decision", bytes.NewReader(body)))
		want := "no\n"
		if sample.BasisPoints < model.Cutoff {
			want = "yes\n"
		}
		if res.Code != http.StatusOK || res.Body.String() != want {
			t.Fatalf("expected only %q: %d %q", want, res.Code, res.Body.String())
		}
		if got := model.risk(sample.Input.Features()); got != sample.BasisPoints {
			t.Fatalf("Python/Go bank parity mismatch: got %d, expected %d", got, sample.BasisPoints)
		}
	}
	bad := httptest.NewRecorder()
	handler.ServeHTTP(bad, httptest.NewRequest(http.MethodPost, "/v1/decision",
		bytes.NewBufferString(`{"fico_score":700,"annual_income_usd":50000,"loan_amount_usd":20000,"term_months":36}`)))
	if bad.Code != http.StatusBadRequest {
		t.Fatalf("missing DTI looked like a bank decision: %d", bad.Code)
	}
}
