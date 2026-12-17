package main

import (
	"context"
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"

	credit "github.com/srin1k3th/k_hacks_finals/loans/core"
)

func TestExplanationUsesStructuredDecisionAndRejectsInventedText(t *testing.T) {
	model, err := credit.EmbeddedModel()
	if err != nil {
		t.Fatal(err)
	}
	c, applicant := credit.Demo()
	facts, err := model.Assess(c, applicant)
	if err != nil {
		t.Fatal(err)
	}
	for _, tt := range []struct {
		name, content, source string
	}{
		{"valid", `{"reason_style":1,"plan_style":1}`, "llm"},
		{"invented claim", `{"reason_style":0,"plan_style":0,"note":"Guaranteed approval"}`, "template"},
		{"invalid index", `{"reason_style":9,"plan_style":0}`, "template"},
		{"missing choice", `{"reason_style":0}`, "template"},
	} {
		t.Run(tt.name, func(t *testing.T) {
			provider := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
				var request completionRequest
				if err := json.NewDecoder(r.Body).Decode(&request); err != nil {
					t.Error(err)
				}
				prompt := request.Messages[1].Content
				for _, want := range []string{"tested_reasons", "tested_improvement_options", "ta", "dispute_credit_entry"} {
					if !strings.Contains(prompt, want) {
						t.Errorf("prompt missing %q", want)
					}
				}
				if strings.Contains(prompt, "statement-01") || strings.Contains(prompt, "Meena") {
					t.Error("prompt contains unnecessary applicant details")
				}
				json.NewEncoder(w).Encode(map[string]any{"choices": []any{map[string]any{"message": map[string]string{"content": tt.content}}}})
			}))
			defer provider.Close()
			got := explain(context.Background(), newNarrator(provider.URL, "test"), facts, "ta")
			if got.Source != tt.source || len(got.Plan) != len(facts.Options) || len(got.Reasons) != len(facts.Reasons) {
				t.Fatalf("explanation: %+v", got)
			}
		})
	}
}
