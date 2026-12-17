package main

import (
	"context"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"encoding/base64"
	"encoding/json"
	"errors"
	"io"
	"math"
	"net/http"
	"strings"

	"github.com/srin1k3th/k_hacks_finals/engine/review"
	credit "github.com/srin1k3th/k_hacks_finals/loans/core"
)

type assessmentResponse struct {
	review.Result
	Assessment       credit.Assessment            `json:"assessment"`
	LendingClubInput *credit.LendingClubApplicant `json:"lendingclub_inputs,omitempty"`
	Token            string                       `json:"explanation_token"`
}

func assessmentEndpoints(mux *http.ServeMux, model credit.Model, llm *narrator, bank *credit.BankClient) {
	surrogate, err := credit.EmbeddedSurrogate()
	if err != nil {
		panic(err) // The checked-in artifact is validated by the model tests.
	}
	room := newRoom(bank, surrogate)
	room.endpoints(mux)
	var key [32]byte
	rand.Read(key[:])

	sendAssessment := func(w http.ResponseWriter, a credit.Assessment, input *credit.LendingClubApplicant) {
		body, err := json.Marshal(a)
		if err != nil {
			fail(w, err)
			return
		}
		token := base64.RawURLEncoding.EncodeToString(body) + "." + base64.RawURLEncoding.EncodeToString(sign(key, body))
		if a.Bank != nil {
			writeJSON(w, struct {
				Assessment credit.Assessment            `json:"assessment"`
				Input      *credit.LendingClubApplicant `json:"lendingclub_inputs"`
				Token      string                       `json:"explanation_token"`
				Initial    map[string]narrative         `json:"initial_explanations"`
			}{Assessment: a, Input: input, Token: token, Initial: map[string]narrative{
				"en": explain(context.Background(), nil, a, "en"),
				"ta": explain(context.Background(), nil, a, "ta"),
			}})
			return
		}
		writeJSON(w, assessmentResponse{Result: a.Review, Assessment: a, Token: token})
	}
	mux.HandleFunc("GET /api/demo", func(w http.ResponseWriter, r *http.Request) {
		c, input := credit.Demo()
		a, err := model.Assess(c, input)
		if err != nil {
			fail(w, err)
			return
		}
		sendAssessment(w, a, nil)
	})
	mux.HandleFunc("POST /api/loans/assess", func(w http.ResponseWriter, r *http.Request) {
		var input credit.Applicant
		if err := readBody(w, r, &input, 2048); err != nil {
			http.Error(w, "Invalid credit input JSON", http.StatusBadRequest)
			return
		}
		a, err := model.Assess(review.Case{}, input)
		if err != nil {
			http.Error(w, err.Error(), http.StatusBadRequest)
			return
		}
		sendAssessment(w, a, nil)
	})
	assessLendingClub := func(w http.ResponseWriter, r *http.Request, input credit.LendingClubApplicant) {
		if bank == nil {
			http.Error(w, "The simulated bank is offline", http.StatusServiceUnavailable)
			return
		}
		active := room.snapshot()
		a, err := active.model.Assess(r.Context(), input, active.client.Query)
		if errors.Is(err, credit.ErrBankUnavailable) {
			http.Error(w, "The simulated bank did not return a decision", http.StatusBadGateway)
			return
		}
		if err != nil {
			http.Error(w, err.Error(), http.StatusBadRequest)
			return
		}
		a.Bank.Profile = active.profile
		a.Bank.ModelID = active.id
		sendAssessment(w, a, &input)
	}
	mux.HandleFunc("GET /api/lendingclub/demo", func(w http.ResponseWriter, r *http.Request) {
		assessLendingClub(w, r, credit.LendingClubDemo())
	})
	mux.HandleFunc("POST /api/lendingclub/assess", func(w http.ResponseWriter, r *http.Request) {
		input := credit.LendingClubApplicant{DTIPercent: math.NaN()}
		if err := readBody(w, r, &input, 2048); err != nil {
			http.Error(w, "Invalid credit input JSON", http.StatusBadRequest)
			return
		}
		assessLendingClub(w, r, input)
	})
	mux.HandleFunc("POST /api/loans/explain", func(w http.ResponseWriter, r *http.Request) {
		var request struct {
			Token    string `json:"token"`
			Language string `json:"language"`
		}
		if err := readBody(w, r, &request, 8192); err != nil || (request.Language != "en" && request.Language != "ta") {
			http.Error(w, "Invalid explanation request", http.StatusBadRequest)
			return
		}
		a, err := readAssessmentToken(key, request.Token)
		if err != nil {
			http.Error(w, "Re-run the assessment before requesting an explanation", http.StatusBadRequest)
			return
		}
		writeJSON(w, explain(r.Context(), llm, a, request.Language))
	})
}

func readBody(w http.ResponseWriter, r *http.Request, value any, limit int64) error {
	decoder := json.NewDecoder(http.MaxBytesReader(w, r.Body, limit))
	decoder.DisallowUnknownFields()
	if err := decoder.Decode(value); err != nil {
		return err
	}
	if decoder.Decode(new(any)) != io.EOF {
		return errors.New("expected one JSON value")
	}
	return nil
}

func readAssessmentToken(key [32]byte, token string) (credit.Assessment, error) {
	data, signature, separated := strings.Cut(token, ".")
	body, bodyErr := base64.RawURLEncoding.DecodeString(data)
	hash, hashErr := base64.RawURLEncoding.DecodeString(signature)
	if !separated || bodyErr != nil || hashErr != nil || !hmac.Equal(hash, sign(key, body)) {
		return credit.Assessment{}, errors.New("invalid assessment token")
	}
	var a credit.Assessment
	err := json.Unmarshal(body, &a)
	return a, err
}

func sign(key [32]byte, body []byte) []byte {
	hash := hmac.New(sha256.New, key[:])
	hash.Write(body)
	return hash.Sum(nil)
}
