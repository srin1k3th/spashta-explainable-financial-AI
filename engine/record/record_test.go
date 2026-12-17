package record

import (
	"bytes"
	"context"
	"errors"
	"path/filepath"
	"sync"
	"testing"
)

func TestConcurrentRetryAndReplayAfterRestart(t *testing.T) {
	ctx := context.Background()
	path := filepath.Join(t.TempDir(), "audit.sqlite")
	store, err := Open(path)
	if err != nil {
		t.Fatal(err)
	}

	var wg sync.WaitGroup
	for _, key := range []string{"meena", "meena", "another-case"} {
		wg.Add(1)
		go func() {
			defer wg.Done()
			if _, err := store.Append(ctx, key, []byte(`{"score":7100}`)); err != nil {
				t.Error(err)
			}
		}()
	}
	wg.Wait()

	var count int
	if err := store.db.QueryRow("SELECT COUNT(*) FROM decisions").Scan(&count); err != nil || count != 2 {
		t.Fatalf("audit rows: %d, err: %v", count, err)
	}
	if err := store.Close(); err != nil {
		t.Fatal(err)
	}
	store, err = Open(path)
	if err != nil {
		t.Fatal(err)
	}
	defer store.Close()

	entry, err := store.GetVerified(ctx, "meena")
	if err != nil || !bytes.Equal(entry.Body, []byte(`{"score":7100}`)) {
		t.Fatalf("reopened entry: %+v, err: %v", entry, err)
	}
	if _, err := store.db.Exec("UPDATE decisions SET body = ? WHERE ticket = ?", []byte(`{"score":7101}`), "meena"); err != nil {
		t.Fatal(err)
	}
	if _, err := store.GetVerified(ctx, "another-case"); !errors.Is(err, ErrBrokenChain) {
		t.Fatalf("tampering should prevent replay: %v", err)
	}
}
