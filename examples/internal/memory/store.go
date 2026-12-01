// Package memory stores scoped, source-labelled summary records.
// Records are application data, not execution checkpoints or verified facts.
package memory

import (
	"context"
	"errors"
	"strings"
	"sync"

	"github.com/linko-zhao/mini-agent-runtime/examples/internal/contextview"
)

var (
	ErrContextRequired = errors.New("memory: context required")
	ErrInvalidEntry    = errors.New("memory: invalid key, source or summary")
	ErrNotFound        = errors.New("memory: record not found")
	ErrStoreRequired   = errors.New("memory: store required")
)

// Key is compared exactly. Scope is trusted host configuration, NOT authorization.
type Key struct {
	Scope string
	ID    string
}

// SourceRef identifies a host-owned transcript revision and [start,end) range.
// Revision is a source revision, NOT this store's version, CAS or authenticity proof.
type SourceRef struct {
	ConversationID string
	Revision       uint64
	StartMessage   int
	EndMessage     int
}

// Entry contains values only. Summary remains lossy text even after storage.
type Entry struct {
	Key     Key
	Summary string
	Source  SourceRef
}

type Store interface {
	Put(context.Context, Entry) error
	Get(context.Context, Key) (Entry, error)
}

// MemoryStore is a concurrent, process-local latest-value store. Zero value works.
// Do not copy after first use. There is no durable write, CAS, history or TTL.
type MemoryStore struct {
	mu      sync.RWMutex
	entries map[Key]Entry
}

func (s *MemoryStore) Put(ctx context.Context, entry Entry) error {
	if err := checkContext(ctx); err != nil {
		return err
	}
	if !validEntry(entry) {
		return ErrInvalidEntry
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if err := ctx.Err(); err != nil {
		return err
	}
	if s.entries == nil {
		s.entries = make(map[Key]Entry)
	}
	s.entries[entry.Key] = entry
	return nil
}

func (s *MemoryStore) Get(ctx context.Context, key Key) (Entry, error) {
	if err := checkContext(ctx); err != nil {
		return Entry{}, err
	}
	if !validKey(key) {
		return Entry{}, ErrInvalidEntry
	}
	s.mu.RLock()
	defer s.mu.RUnlock()
	if err := ctx.Err(); err != nil {
		return Entry{}, err
	}
	entry, ok := s.entries[key]
	if !ok {
		return Entry{}, ErrNotFound
	}
	return entry, nil
}

// FromCompressedView captures a host-asserted source range. It checks metadata,
// not message contents, transcript existence, permissions or summary truth.
func FromCompressedView(key Key, conversationID string, revision uint64, view contextview.CompressedView) (Entry, error) {
	if view.SummarizedMessages <= 0 || view.RetainedMessages <= 0 ||
		view.HistoryMessages <= view.SummarizedMessages ||
		view.HistoryMessages-view.SummarizedMessages != view.RetainedMessages {
		return Entry{}, ErrInvalidEntry
	}
	entry := Entry{Key: key, Summary: view.Summary, Source: SourceRef{
		ConversationID: conversationID, Revision: revision,
		StartMessage: 0, EndMessage: view.SummarizedMessages,
	}}
	if !validEntry(entry) {
		return Entry{}, ErrInvalidEntry
	}
	return entry, nil
}

// SaveSummary performs one explicit Put. An error (including cancellation after
// Put) does NOT prove that no record was written. It does not retry or read back.
func SaveSummary(ctx context.Context, store Store, key Key, conversationID string, revision uint64, view contextview.CompressedView) (Entry, error) {
	if err := checkContext(ctx); err != nil {
		return Entry{}, err
	}
	entry, err := FromCompressedView(key, conversationID, revision, view)
	if err != nil {
		return Entry{}, err
	}
	if store == nil {
		return Entry{}, ErrStoreRequired
	}
	if err := ctx.Err(); err != nil {
		return Entry{}, err
	}
	err = store.Put(ctx, entry)
	if cancelled := ctx.Err(); cancelled != nil {
		return Entry{}, cancelled
	}
	if err != nil {
		return Entry{}, err
	}
	return entry, nil
}

func checkContext(ctx context.Context) error {
	if ctx == nil {
		return ErrContextRequired
	}
	return ctx.Err()
}
func validKey(key Key) bool {
	return strings.TrimSpace(key.Scope) != "" && strings.TrimSpace(key.ID) != ""
}
func validEntry(entry Entry) bool {
	return validKey(entry.Key) && strings.TrimSpace(entry.Summary) != "" &&
		strings.TrimSpace(entry.Source.ConversationID) != "" && entry.Source.Revision > 0 &&
		entry.Source.StartMessage >= 0 && entry.Source.EndMessage > entry.Source.StartMessage
}
