package memory

import (
	"context"
	"errors"
	"sync"
	"sync/atomic"
	"testing"
)

func day34Fixture() (Entry, Entry) {
	old := Entry{Key: Key{"tenant-a", "summary"}, Summary: "old summary", Source: SourceRef{"conversation", 7, 0, 2}}
	next := Entry{Key: old.Key, Summary: "new summary", Source: SourceRef{"conversation", 8, 0, 4}}
	return old, next
}
func day34Put(t *testing.T, s *MemoryStore, entry Entry) {
	t.Helper()
	if err := s.Put(context.Background(), entry); err != nil {
		t.Fatal(err)
	}
}
func day34Get(t *testing.T, s *MemoryStore, key Key, want Entry, wantErr error) {
	t.Helper()
	got, err := s.Get(context.Background(), key)
	if got != want || !errors.Is(err, wantErr) {
		t.Fatalf("Get = %#v, %v; want %#v, %v", got, err, want, wantErr)
	}
}
func day34Result(t *testing.T, got bool, err error, want bool, wantErr error) {
	t.Helper()
	if got != want || !errors.Is(err, wantErr) {
		t.Fatalf("result = %v, %v; want %v, %v", got, err, want, wantErr)
	}
}

func TestDay34ReplaceAndInvalidate(t *testing.T) {
	ctx := context.Background()
	var s MemoryStore
	old, next := day34Fixture()
	other := old
	other.Key.Scope = "tenant-b"
	day34Put(t, &s, old)
	day34Put(t, &s, other)

	ok, err := s.ReplaceIfCurrent(ctx, old, next)
	day34Result(t, ok, err, true, nil)
	day34Get(t, &s, old.Key, next, nil)
	// An invalidator based on old observation must not erase a newer summary.
	ok, err = s.InvalidateIfCurrent(ctx, old)
	day34Result(t, ok, err, false, nil)
	day34Get(t, &s, old.Key, next, nil)
	// Day33 stays strict about host-declared source; it does not silently accept
	// new data under a request pinned to an older source.
	_, err = Recall(ctx, &s, RecallRequest{Key: old.Key, ExpectedSource: old.Source, MaxSummaryBytes: 100})
	if !errors.Is(err, ErrRecallEntry) {
		t.Fatalf("stale recall: %v", err)
	}
	hit, err := Recall(ctx, &s, RecallRequest{Key: next.Key, ExpectedSource: next.Source, MaxSummaryBytes: 100})
	if err != nil || !hit.Found || hit.Entry != next {
		t.Fatalf("fresh recall: %#v, %v", hit, err)
	}
	ok, err = s.InvalidateIfCurrent(ctx, next)
	day34Result(t, ok, err, true, nil)
	day34Get(t, &s, old.Key, Entry{}, ErrNotFound)
	hit, err = Recall(ctx, &s, RecallRequest{Key: next.Key, ExpectedSource: next.Source, MaxSummaryBytes: 100})
	if err != nil || hit != (RecallResult{}) {
		t.Fatalf("invalidated recall: %#v, %v", hit, err)
	}
	day34Get(t, &s, other.Key, other, nil)
}

func TestDay34MissAndExactComparison(t *testing.T) {
	ctx := context.Background()
	var s MemoryStore
	old, next := day34Fixture()
	ok, err := s.ReplaceIfCurrent(ctx, old, next)
	day34Result(t, ok, err, false, nil)
	ok, err = s.InvalidateIfCurrent(ctx, old)
	day34Result(t, ok, err, false, nil)
	day34Get(t, &s, old.Key, Entry{}, ErrNotFound)
	sameRevision := old
	sameRevision.Summary = "different summary at same source"
	day34Put(t, &s, sameRevision)
	ok, err = s.ReplaceIfCurrent(ctx, old, next)
	day34Result(t, ok, err, false, nil)
	ok, err = s.InvalidateIfCurrent(ctx, old)
	day34Result(t, ok, err, false, nil)
	day34Get(t, &s, old.Key, sameRevision, nil)
	// Source range is part of the comparison, not just the revision.
	wrongRange := sameRevision
	wrongRange.Source.EndMessage++
	ok, err = s.InvalidateIfCurrent(ctx, wrongRange)
	day34Result(t, ok, err, false, nil)
	day34Get(t, &s, old.Key, sameRevision, nil)
}

func TestDay34ValidationAndCancellation(t *testing.T) {
	ctx := context.Background()
	var s MemoryStore
	old, next := day34Fixture()
	day34Put(t, &s, old)
	badKey := next
	badKey.Key.Scope = "tenant-b"
	badConversation := next
	badConversation.Source.ConversationID = "other"
	equal := next
	equal.Source.Revision = old.Source.Revision
	older := next
	older.Source.Revision = old.Source.Revision - 1
	invalidRange := next
	invalidRange.Source.EndMessage = 0
	for _, candidate := range []Entry{badKey, badConversation, equal, older, invalidRange, {}} {
		ok, err := s.ReplaceIfCurrent(ctx, old, candidate)
		day34Result(t, ok, err, false, ErrInvalidEntry)
	}
	ok, err := s.ReplaceIfCurrent(ctx, Entry{}, next)
	day34Result(t, ok, err, false, ErrInvalidEntry)
	ok, err = s.InvalidateIfCurrent(ctx, Entry{})
	day34Result(t, ok, err, false, ErrInvalidEntry)
	ok, err = s.ReplaceIfCurrent(nil, old, next)
	day34Result(t, ok, err, false, ErrContextRequired)
	ok, err = s.InvalidateIfCurrent(nil, old)
	day34Result(t, ok, err, false, ErrContextRequired)
	cancelled, cancel := context.WithCancel(ctx)
	cancel()
	ok, err = s.ReplaceIfCurrent(cancelled, old, next)
	day34Result(t, ok, err, false, context.Canceled)
	ok, err = s.InvalidateIfCurrent(cancelled, old)
	day34Result(t, ok, err, false, context.Canceled)
	day34Get(t, &s, old.Key, old, nil)
}

func TestDay34ConcurrentMaintenance(t *testing.T) {
	ctx := context.Background()
	t.Run("two replacements", func(t *testing.T) {
		var s MemoryStore
		old, next := day34Fixture()
		day34Put(t, &s, old)
		start := make(chan struct{})
		var wins atomic.Int32
		var wg sync.WaitGroup
		for i := 0; i < 16; i++ {
			wg.Add(1)
			go func() {
				defer wg.Done()
				<-start
				ok, err := s.ReplaceIfCurrent(ctx, old, next)
				if err != nil {
					t.Errorf("replace: %v", err)
				}
				if ok {
					wins.Add(1)
				}
			}()
		}
		close(start)
		wg.Wait()
		if wins.Load() != 1 {
			t.Fatalf("wins = %d, want 1", wins.Load())
		}
		day34Get(t, &s, old.Key, next, nil)
	})
	t.Run("replacement vs invalidation", func(t *testing.T) {
		var s MemoryStore
		old, next := day34Fixture()
		day34Put(t, &s, old)
		start := make(chan struct{})
		var replaced, invalidated bool
		var replaceErr, invalidateErr error
		var wg sync.WaitGroup
		wg.Add(2)
		go func() {
			defer wg.Done()
			<-start
			replaced, replaceErr = s.ReplaceIfCurrent(ctx, old, next)
		}()
		go func() {
			defer wg.Done()
			<-start
			invalidated, invalidateErr = s.InvalidateIfCurrent(ctx, old)
		}()
		close(start)
		wg.Wait()
		if replaceErr != nil || invalidateErr != nil || replaced == invalidated {
			t.Fatalf("replace=%v %v invalidate=%v %v", replaced, replaceErr, invalidated, invalidateErr)
		}
		if replaced {
			day34Get(t, &s, old.Key, next, nil)
		} else {
			day34Get(t, &s, old.Key, Entry{}, ErrNotFound)
		}
	})
}
