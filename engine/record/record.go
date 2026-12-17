// Package record persists correction requests and their hash chain.
package record

import (
	"context"
	"crypto/sha256"
	"database/sql"
	"encoding/hex"
	"errors"
	"fmt"

	_ "modernc.org/sqlite"
)

var ErrBrokenChain = errors.New("audit hash chain does not match stored records")

type Entry struct {
	Ticket string
	Body   []byte
	Hash   string
}

type Store struct {
	db *sql.DB
}

// Open uses a single connection to serialize writes in the local demo process.
func Open(path string) (*Store, error) {
	db, err := sql.Open("sqlite", path)
	if err != nil {
		return nil, err
	}
	db.SetMaxOpenConns(1)
	_, err = db.Exec(`CREATE TABLE IF NOT EXISTS decisions (
		id INTEGER PRIMARY KEY,
		ticket TEXT NOT NULL UNIQUE,
		body BLOB NOT NULL,
		hash TEXT NOT NULL
	)`)
	if err != nil {
		db.Close()
		return nil, err
	}
	return &Store{db: db}, nil
}

func (s *Store) Close() error { return s.db.Close() }

func (s *Store) Append(ctx context.Context, ticket string, body []byte) (Entry, error) {
	tx, err := s.db.BeginTx(ctx, nil)
	if err != nil {
		return Entry{}, err
	}
	defer tx.Rollback()

	entry, previous, err := scanChain(ctx, tx, ticket)
	if err != nil {
		return Entry{}, err
	}
	if entry.Ticket != "" {
		return entry, nil
	}

	entry = Entry{Ticket: ticket, Body: body, Hash: hashRecord(previous, ticket, body)}
	if _, err := tx.ExecContext(ctx, "INSERT INTO decisions (ticket, body, hash) VALUES (?, ?, ?)", ticket, body, entry.Hash); err != nil {
		return Entry{}, err
	}
	if err := tx.Commit(); err != nil {
		return Entry{}, err
	}
	return entry, nil
}

func (s *Store) GetVerified(ctx context.Context, ticket string) (Entry, error) {
	entry, _, err := scanChain(ctx, s.db, ticket)
	if err == nil && entry.Ticket == "" {
		err = sql.ErrNoRows
	}
	return entry, err
}

type chainReader interface {
	QueryContext(context.Context, string, ...any) (*sql.Rows, error)
}

func scanChain(ctx context.Context, reader chainReader, ticket string) (Entry, string, error) {
	rows, err := reader.QueryContext(ctx, "SELECT ticket, body, hash FROM decisions ORDER BY id")
	if err != nil {
		return Entry{}, "", err
	}
	defer rows.Close()

	var found Entry
	previous := ""
	for rows.Next() {
		var entry Entry
		if err := rows.Scan(&entry.Ticket, &entry.Body, &entry.Hash); err != nil {
			return Entry{}, "", err
		}
		if entry.Hash != hashRecord(previous, entry.Ticket, entry.Body) {
			return Entry{}, "", fmt.Errorf("%w at %s", ErrBrokenChain, entry.Ticket)
		}
		if entry.Ticket == ticket {
			found = entry
		}
		previous = entry.Hash
	}
	return found, previous, rows.Err()
}

func hashRecord(previous, ticket string, body []byte) string {
	h := sha256.New()
	fmt.Fprintf(h, "%s:%d:%s:", previous, len(ticket), ticket)
	h.Write(body)
	return hex.EncodeToString(h.Sum(nil))
}
