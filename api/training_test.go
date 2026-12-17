package main

import (
	"encoding/json"
	"net/http"
	"net/http/httptest"
	"strings"
	"sync/atomic"
	"testing"
	"time"

	credit "github.com/srin1k3th/k_hacks_finals/loans/core"
)

func TestProfileSwitchTrainsAndPublishesMatchedPair(t *testing.T) {
	var queries atomic.Int32
	release := make(chan struct{})
	bank := httptest.NewServer(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path != "/v1/profiles/scorecard/decision" {
			http.NotFound(w, r)
			return
		}
		queries.Add(1)
		<-release
		var input credit.LendingClubApplicant
		if err := json.NewDecoder(r.Body).Decode(&input); err != nil {
			t.Error(err)
			return
		}
		if input.FICO >= 730 {
			w.Write([]byte("yes"))
		} else {
			w.Write([]byte("no"))
		}
	}))
	defer bank.Close()
	model, err := credit.EmbeddedSurrogate()
	if err != nil {
		t.Fatal(err)
	}
	room := newRoom(credit.NewBankClient(bank.URL), model)
	mux := http.NewServeMux()
	room.endpoints(mux)
	start := func(profile string) int {
		w := httptest.NewRecorder()
		mux.ServeHTTP(w, httptest.NewRequest("POST", "/api/training", strings.NewReader(`{"profile":"`+profile+`"}`)))
		return w.Code
	}
	first := start("scorecard")
	during := room.snapshot()
	conflict := start("conservative")
	close(release)
	if first != 202 || during.profile != "standard" || conflict != 409 {
		t.Fatalf("start=%d active=%s concurrent=%d", first, during.profile, conflict)
	}
	wait := func() trainingStatus {
		t.Helper()
		for until := time.Now().Add(10 * time.Second); time.Now().Before(until); {
			w := httptest.NewRecorder()
			mux.ServeHTTP(w, httptest.NewRequest("GET", "/api/training", nil))
			var s trainingStatus
			if err := json.Unmarshal(w.Body.Bytes(), &s); err != nil {
				t.Fatal(err)
			}
			if s.State != "training" {
				return s
			}
			time.Sleep(time.Millisecond * 10)
		}
		t.Fatal("training timeout")
		return trainingStatus{}
	}
	status := wait()
	active := room.snapshot()
	if status.State != "ready" || active.profile != "scorecard" || active.model.HoldoutMatches < 230 || queries.Load() != 1250 || !strings.Contains(strings.Join(status.Lines, "\n"), "Epoch 150/150") {
		t.Fatalf("unexpected result %+v", status)
	}
	if start("conservative") != 202 {
		t.Fatal("retry did not start")
	}
	failed := wait()
	if failed.State != "failed" || room.snapshot().id != active.id {
		t.Fatalf("failed run displaced trained model %+v", failed)
	}
}
