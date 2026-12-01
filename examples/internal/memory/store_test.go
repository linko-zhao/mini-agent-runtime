package memory_test

import (
	"context"
	"errors"
	"fmt"
	"reflect"
	"sync"
	"testing"
	"time"

	"github.com/linko-zhao/mini-agent-runtime/examples/internal/contextview"
	"github.com/linko-zhao/mini-agent-runtime/examples/internal/memory"
	"github.com/linko-zhao/mini-agent-runtime/examples/internal/model"
)

func key32() memory.Key { return memory.Key{Scope: "reader", ID: "summary-1"} }
func view32() contextview.CompressedView {
	return contextview.CompressedView{View: contextview.View{HistoryMessages: 6}, RetainedMessages: 4, SummarizedMessages: 2, Summary: "上次已有记录"}
}
func entry32() memory.Entry {
	return memory.Entry{Key: key32(), Summary: "上次已有记录", Source: memory.SourceRef{ConversationID: "conversation-1", Revision: 7, StartMessage: 0, EndMessage: 2}}
}

type store32 struct {
	put func(context.Context, memory.Entry) error
	get func(context.Context, memory.Key) (memory.Entry, error)
}

func (s store32) Put(ctx context.Context, e memory.Entry) error { return s.put(ctx, e) }
func (s store32) Get(ctx context.Context, k memory.Key) (memory.Entry, error) {
	if s.get == nil {
		return memory.Entry{}, errors.New("unexpected Get")
	}
	return s.get(ctx, k)
}

func TestDay32FromCompressedView(t *testing.T) {
	v := view32()
	e, err := memory.FromCompressedView(key32(), "conversation-1", 7, v)
	if err != nil || e != entry32() {
		t.Fatalf("entry=%+v err=%v", e, err)
	}
	e.Summary = "changed"
	e.Source.EndMessage = 99
	if v.Summary != "上次已有记录" || v.SummarizedMessages != 2 {
		t.Fatal("source view changed")
	}
	for _, name := range []string{"no_summary", "blank", "negative_retained", "bad_count", "zero_revision", "blank_source", "blank_scope", "blank_id"} {
		t.Run(name, func(t *testing.T) {
			v := view32()
			key := key32()
			conversation := "conversation-1"
			revision := uint64(7)
			switch name {
			case "no_summary":
				v.SummarizedMessages = 0
			case "blank":
				v.Summary = " \n"
			case "negative_retained":
				v.RetainedMessages = -1
			case "bad_count":
				v.HistoryMessages = 7
			case "zero_revision":
				revision = 0
			case "blank_source":
				conversation = " "
			case "blank_scope":
				key.Scope = " "
			case "blank_id":
				key.ID = ""
			}
			got, err := memory.FromCompressedView(key, conversation, revision, v)
			if got != (memory.Entry{}) || !errors.Is(err, memory.ErrInvalidEntry) {
				t.Fatal("invalid metadata accepted", err)
			}
		})
	}
}

func TestDay32MemoryStore(t *testing.T) {
	ctx := context.Background()
	var s memory.MemoryStore
	e := entry32()
	if got, err := s.Get(ctx, e.Key); got != (memory.Entry{}) || !errors.Is(err, memory.ErrNotFound) {
		t.Fatal("empty store")
	}
	if err := s.Put(ctx, e); err != nil {
		t.Fatal(err)
	}
	got, err := s.Get(ctx, e.Key)
	if err != nil || got != e {
		t.Fatal("read", err)
	}
	e.Summary = "caller change"
	got.Summary = "reader change"
	got.Source.Revision = 99
	if again, err := s.Get(ctx, key32()); err != nil || again != entry32() {
		t.Fatal("value ownership", err)
	}
	// Explicit latest Put wins. A smaller SOURCE revision is also allowed: no CAS.
	replacement := entry32()
	replacement.Summary = "replacement"
	replacement.Source.Revision = 1
	if err := s.Put(ctx, replacement); err != nil {
		t.Fatal(err)
	}
	if got, err := s.Get(ctx, key32()); err != nil || got != replacement {
		t.Fatal("replace", err)
	}
	other := entry32()
	other.Key.Scope = "other"
	other.Summary = "other scope"
	if err := s.Put(ctx, other); err != nil {
		t.Fatal(err)
	}
	if got, _ := s.Get(ctx, key32()); got != replacement {
		t.Fatal("cross scope")
	}
	// Tuple keys avoid ambiguous slash concatenation; exact spelling is preserved.
	for i, k := range []memory.Key{{Scope: "a/b", ID: "c"}, {Scope: "a", ID: "b/c"}, {Scope: " reader ", ID: "summary-1"}} {
		e := entry32()
		e.Key = k
		e.Summary = fmt.Sprint(i)
		if err := s.Put(ctx, e); err != nil {
			t.Fatal(err)
		}
		if got, err := s.Get(ctx, k); err != nil || got != e {
			t.Fatal("exact key", err)
		}
	}
	var fresh memory.MemoryStore
	if _, err := fresh.Get(ctx, key32()); !errors.Is(err, memory.ErrNotFound) {
		t.Fatal("new instance is not durable")
	}
}

func TestDay32StoreValidation(t *testing.T) {
	ctx := context.Background()
	var s memory.MemoryStore
	for _, name := range []string{"scope", "id", "summary", "conversation", "revision", "negative_start", "empty_range", "reverse_range"} {
		t.Run(name, func(t *testing.T) {
			e := entry32()
			switch name {
			case "scope":
				e.Key.Scope = " "
			case "id":
				e.Key.ID = ""
			case "summary":
				e.Summary = " "
			case "conversation":
				e.Source.ConversationID = ""
			case "revision":
				e.Source.Revision = 0
			case "negative_start":
				e.Source.StartMessage = -1
			case "empty_range":
				e.Source.EndMessage = 0
			case "reverse_range":
				e.Source.StartMessage = 3
			}
			if err := s.Put(ctx, e); !errors.Is(err, memory.ErrInvalidEntry) {
				t.Fatal(err)
			}
		})
	}
	if got, err := s.Get(ctx, memory.Key{}); got != (memory.Entry{}) || !errors.Is(err, memory.ErrInvalidEntry) {
		t.Fatal("invalid key")
	}
	if _, err := s.Get(ctx, key32()); !errors.Is(err, memory.ErrNotFound) {
		t.Fatal("invalid writes created a record")
	}
}

func TestDay32SaveSummary(t *testing.T) {
	ctx := context.WithValue(context.Background(), struct{}{}, "identity")
	calls := 0
	s := store32{put: func(actual context.Context, e memory.Entry) error {
		calls++
		if actual != ctx || e != entry32() {
			t.Fatal("put input")
		}
		e.Summary = "local change"
		return nil
	}}
	e, err := memory.SaveSummary(ctx, s, key32(), "conversation-1", 7, view32())
	if err != nil || e != entry32() || calls != 1 {
		t.Fatal("save", err)
	}
	if e, err := memory.SaveSummary(ctx, nil, key32(), "conversation-1", 7, view32()); e != (memory.Entry{}) || !errors.Is(err, memory.ErrStoreRequired) {
		t.Fatal("nil store")
	}
	cause := errors.New("backend unavailable")
	s = store32{put: func(context.Context, memory.Entry) error { calls++; return cause }}
	before := calls
	e, err = memory.SaveSummary(ctx, s, key32(), "conversation-1", 7, view32())
	if e != (memory.Entry{}) || !errors.Is(err, cause) || calls != before+1 {
		t.Fatal("cause or retry", err)
	}
	before = calls
	e, err = memory.SaveSummary(ctx, s, key32(), "conversation-1", 7, contextview.CompressedView{})
	if e != (memory.Entry{}) || !errors.Is(err, memory.ErrInvalidEntry) || calls != before {
		t.Fatal("invalid view reached store")
	}
}

type summary32 struct{}

func (summary32) Summarize(context.Context, []model.Message) (string, error) {
	return "上次已有记录", nil
}
func TestDay32CumulativeCapture(t *testing.T) {
	h := []model.Message{{Role: "user", Content: "old"}, {Role: "assistant", Content: "record"}, {Role: "user", Content: "read doc-1"}, {Role: "assistant", Content: "done"}}
	before := append([]model.Message(nil), h...)
	c, err := contextview.NewCompressor(contextview.NewBuilder("rules"), 4, summary32{})
	if err != nil {
		t.Fatal(err)
	}
	v, err := c.Build(context.Background(), h)
	if err != nil {
		t.Fatal(err)
	}
	var s memory.MemoryStore
	e, err := memory.SaveSummary(context.Background(), &s, key32(), "conversation-1", 7, v)
	if err != nil || e.Source.EndMessage != 2 || e.Summary != "上次已有记录" || !reflect.DeepEqual(h, before) {
		t.Fatal("cumulative capture", err)
	}
	got, err := s.Get(context.Background(), key32())
	if err != nil || got != e {
		t.Fatal("readback", err)
	}
}

func TestDay32Cancellation(t *testing.T) {
	var s memory.MemoryStore
	e := entry32()
	if err := s.Put(nil, e); !errors.Is(err, memory.ErrContextRequired) {
		t.Fatal(err)
	}
	if got, err := s.Get(nil, e.Key); got != (memory.Entry{}) || !errors.Is(err, memory.ErrContextRequired) {
		t.Fatal(err)
	}
	if got, err := memory.SaveSummary(nil, &s, key32(), "conversation-1", 7, view32()); got != (memory.Entry{}) || !errors.Is(err, memory.ErrContextRequired) {
		t.Fatal(err)
	}
	cancelled, cancel := context.WithCancel(context.Background())
	cancel()
	expired, stop := context.WithDeadline(context.Background(), time.Unix(1, 0))
	defer stop()
	for _, ctx := range []context.Context{cancelled, expired} {
		if err := s.Put(ctx, memory.Entry{}); !errors.Is(err, ctx.Err()) {
			t.Fatal("context priority put")
		}
		if got, err := s.Get(ctx, memory.Key{}); got != (memory.Entry{}) || !errors.Is(err, ctx.Err()) {
			t.Fatal("context priority get")
		}
		called := false
		port := store32{put: func(context.Context, memory.Entry) error { called = true; return nil }}
		if got, err := memory.SaveSummary(ctx, port, key32(), "conversation-1", 7, view32()); got != (memory.Entry{}) || !errors.Is(err, ctx.Err()) || called {
			t.Fatal("pre-cancel saved")
		}
	}
	if _, err := s.Get(context.Background(), key32()); !errors.Is(err, memory.ErrNotFound) {
		t.Fatal("cancelled put committed")
	}
	// A real Put can commit BEFORE cancellation and return late. No rollback claim.
	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()
	written, release := make(chan struct{}), make(chan struct{})
	done := make(chan error, 1)
	port := store32{put: func(actual context.Context, e memory.Entry) error {
		if actual != ctx {
			panic("context changed")
		}
		if err := s.Put(actual, e); err != nil {
			return err
		}
		close(written)
		<-release
		return errors.New("late transport error")
	}}
	go func() {
		got, err := memory.SaveSummary(ctx, port, key32(), "conversation-1", 7, view32())
		if got != (memory.Entry{}) {
			done <- errors.New("late receipt accepted")
			return
		}
		done <- err
	}()
	<-written
	cancel()
	close(release)
	if err := <-done; !errors.Is(err, context.Canceled) {
		t.Fatal("late error priority", err)
	}
	if got, err := s.Get(context.Background(), key32()); err != nil || got != entry32() {
		t.Fatal("cancel does not undo committed write", err)
	}
}

func TestDay32ConcurrentStore(t *testing.T) {
	var s memory.MemoryStore
	ctx := context.Background()
	var wg sync.WaitGroup
	for i := 0; i < 16; i++ {
		wg.Add(1)
		go func(i int) {
			defer wg.Done()
			e := entry32()
			e.Key.ID = fmt.Sprint(i)
			e.Summary = fmt.Sprint(i)
			if err := s.Put(ctx, e); err != nil {
				t.Error(err)
				return
			}
			if got, err := s.Get(ctx, e.Key); err != nil || got != e {
				t.Error("distinct key", err)
			}
			// Same-key reads observe some complete writer value, never a torn record.
			e.Key = key32()
			if err := s.Put(ctx, e); err != nil {
				t.Error(err)
				return
			}
			got, err := s.Get(ctx, key32())
			if err != nil || got.Source != entry32().Source || got.Summary == "" {
				t.Error("shared key", err)
			}
		}(i)
	}
	wg.Wait()
}
