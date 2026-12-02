package memory

import (
	"context"
	"encoding/json"
	"errors"
	"fmt"
	"reflect"
	"strings"
	"sync"
	"sync/atomic"
	"testing"
	"time"

	"github.com/linko-zhao/mini-agent-runtime/examples/internal/contextview"
	"github.com/linko-zhao/mini-agent-runtime/examples/internal/model"
)

type day33Store struct {
	get        func(context.Context, Key) (Entry, error)
	gets, puts atomic.Int32
}

func (s *day33Store) Get(ctx context.Context, k Key) (Entry, error) {
	s.gets.Add(1)
	return s.get(ctx, k)
}
func (s *day33Store) Put(context.Context, Entry) error { s.puts.Add(1); return nil }

type day33Model func(context.Context, []model.Message) (*model.Response, error)

func (f day33Model) Generate(c context.Context, m []model.Message) (*model.Response, error) {
	return f(c, m)
}
func day33Fixture() (Entry, RecallRequest) {
	e := Entry{Key: Key{"reader", "summary-1"}, Summary: "记忆", Source: SourceRef{"conversation-1", 7, 0, 2}}
	return e, RecallRequest{e.Key, e.Source, len(e.Summary)}
}
func day33History() []model.Message {
	return []model.Message{{Role: "user", Content: "查资料"}, {Role: "assistant", ToolCalls: []model.ToolCall{{ID: "a", Name: "search", Arguments: json.RawMessage(`{"q":"x"}`)}}}, {Role: "tool", ToolCallID: "a", Content: "资料"}, {Role: "user", Content: "继续"}}
}
func day33Zero(t *testing.T, r RecallResult, err, want error) {
	t.Helper()
	if r != (RecallResult{}) || !errors.Is(err, want) {
		t.Fatalf("got %#v %v want zero %v", r, err, want)
	}
}

func TestDay33Recall(t *testing.T) {
	e, q := day33Fixture()
	ctx := context.WithValue(context.Background(), struct{}{}, "original")
	s := &day33Store{get: func(c context.Context, k Key) (Entry, error) {
		if c != ctx || k != q.Key {
			t.Fatal("changed context/key")
		}
		return e, nil
	}}
	r, err := Recall(ctx, s, q)
	if err != nil || !r.Found || r.Entry != e || s.gets.Load() != 1 || s.puts.Load() != 0 {
		t.Fatalf("%#v %v", r, err)
	}
	r.Entry.Summary = "changed"
	if e.Summary != "记忆" {
		t.Fatal("alias")
	}
	q.MaxSummaryBytes--
	r, err = Recall(ctx, s, q)
	day33Zero(t, r, err, ErrRecallBudget)
}
func TestDay33Request(t *testing.T) {
	_, q := day33Fixture()
	cases := []RecallRequest{q, q, q, q, q, q, q}
	cases[0].Key.Scope = " "
	cases[1].Key.ID = ""
	cases[2].ExpectedSource.ConversationID = " "
	cases[3].ExpectedSource.Revision = 0
	cases[4].ExpectedSource.StartMessage = -1
	cases[5].ExpectedSource.EndMessage = 0
	cases[6].MaxSummaryBytes = 0
	for i, bad := range cases {
		t.Run(fmt.Sprint(i), func(t *testing.T) {
			s := &day33Store{get: func(context.Context, Key) (Entry, error) { t.Fatal("unexpected Get"); return Entry{}, nil }}
			r, err := Recall(context.Background(), s, bad)
			day33Zero(t, r, err, ErrRecallRequest)
			if s.gets.Load() != 0 {
				t.Fatal("Get")
			}
		})
	}
	r, err := Recall(context.Background(), nil, q)
	day33Zero(t, r, err, ErrStoreRequired)
}
func TestDay33MissAndFailures(t *testing.T) {
	e, q := day33Fixture()
	cause := errors.New("backend")
	for _, tc := range []struct {
		name      string
		entry     Entry
		err, want error
	}{
		{"wrapped miss", e, fmt.Errorf("read: %w", ErrNotFound), nil}, {"backend", e, fmt.Errorf("read: %w", cause), cause}, {"text is not sentinel", e, errors.New("record not found"), errors.New("unused")},
		{"wrong key", func() Entry { x := e; x.Key.ID = "other"; return x }(), nil, ErrRecallEntry}, {"source", func() Entry { x := e; x.Source.Revision++; return x }(), nil, ErrRecallEntry}, {"blank", func() Entry { x := e; x.Summary = " "; return x }(), nil, ErrRecallEntry},
	} {
		t.Run(tc.name, func(t *testing.T) {
			s := &day33Store{get: func(context.Context, Key) (Entry, error) { return tc.entry, tc.err }}
			r, err := Recall(context.Background(), s, q)
			if tc.name == "text is not sentinel" {
				tc.want = tc.err
			}
			day33Zero(t, r, err, tc.want)
			if s.gets.Load() != 1 || s.puts.Load() != 0 {
				t.Fatal("counts")
			}
		})
	}
}
func TestDay33GenerateOwnedInput(t *testing.T) {
	e, q := day33Fixture()
	s := &day33Store{get: func(context.Context, Key) (Entry, error) { return e, nil }}
	history := day33History()
	before, _ := json.Marshal(history)
	response := &model.Response{Message: model.Message{Role: "assistant", ToolCalls: []model.ToolCall{{ID: "r", Name: "search", Arguments: json.RawMessage(`{}`)}}}, FinishReason: model.FinishToolCalls, Usage: model.Usage{InputTokens: 8, OutputTokens: 2}}
	next := day33Model(func(_ context.Context, m []model.Message) (*model.Response, error) {
		if len(m) != 6 || m[0].Role != "system" || m[0].Content != "规则" || m[1].Role != "user" || !strings.Contains(m[1].Content, MemoryPrefix+e.Summary) || !strings.Contains(m[1].Content, "conversation-1@7 [0,2)") || !reflect.DeepEqual(m[2:], history) {
			t.Fatalf("input %#v", m)
		}
		m[3].ToolCalls[0].Arguments[0] = '!'
		m[2].Content = "mutated"
		return response, nil
	})
	got, err := GenerateWithMemory(context.Background(), s, q, contextview.NewBuilder("规则"), next, history)
	if err != nil || got == response || !reflect.DeepEqual(got, response) {
		t.Fatalf("%#v %v", got, err)
	}
	got.Message.ToolCalls[0].Arguments[0] = '!'
	if string(response.Message.ToolCalls[0].Arguments) != "{}" {
		t.Fatal("response alias")
	}
	after, _ := json.Marshal(history)
	if string(before) != string(after) || s.gets.Load() != 1 || s.puts.Load() != 0 {
		t.Fatal("history/count")
	}
}
func TestDay33GenerateBoundaries(t *testing.T) {
	e, q := day33Fixture()
	calls := 0
	s := &day33Store{get: func(context.Context, Key) (Entry, error) { return Entry{}, fmt.Errorf("wrapped: %w", ErrNotFound) }}
	next := day33Model(func(_ context.Context, m []model.Message) (*model.Response, error) {
		calls++
		if !reflect.DeepEqual(m, day33History()) {
			t.Fatal("miss changed input")
		}
		return &model.Response{Message: model.Message{Role: "assistant", Content: "ok"}}, nil
	})
	if _, err := GenerateWithMemory(context.Background(), s, q, &contextview.Builder{}, next, day33History()); err != nil || calls != 1 {
		t.Fatal(err)
	}
	before := s.gets.Load()
	if _, err := GenerateWithMemory(context.Background(), s, q, nil, next, day33History()); !errors.Is(err, ErrBuilderRequired) {
		t.Fatal(err)
	}
	if _, err := GenerateWithMemory(context.Background(), s, q, &contextview.Builder{}, next, []model.Message{{Role: "tool"}}); !errors.Is(err, contextview.ErrInvalidHistory) {
		t.Fatal(err)
	}
	if before != s.gets.Load() {
		t.Fatal("read before validation")
	}
	s.get = func(context.Context, Key) (Entry, error) { return e, nil }
	for _, tc := range []struct {
		next model.Model
		want error
	}{{nil, contextview.ErrModelRequired}, {day33Model(func(context.Context, []model.Message) (*model.Response, error) { return nil, nil }), contextview.ErrNilResponse}} {
		if r, err := GenerateWithMemory(context.Background(), s, q, &contextview.Builder{}, tc.next, day33History()); r != nil || !errors.Is(err, tc.want) {
			t.Fatalf("%#v %v", r, err)
		}
	}
	cause := errors.New("model failure")
	if r, err := GenerateWithMemory(context.Background(), s, q, &contextview.Builder{}, day33Model(func(context.Context, []model.Message) (*model.Response, error) {
		return &model.Response{}, fmt.Errorf("generate: %w", cause)
	}), day33History()); r != nil || !errors.Is(err, cause) {
		t.Fatal(err)
	}
}
func TestDay33Cancellation(t *testing.T) {
	e, q := day33Fixture()
	s := &day33Store{get: func(context.Context, Key) (Entry, error) { t.Fatal("Get after early cancel"); return e, nil }}
	r, err := Recall(nil, s, q)
	day33Zero(t, r, err, ErrContextRequired)
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	r, err = Recall(ctx, s, q)
	day33Zero(t, r, err, context.Canceled)
	expired, stop := context.WithDeadline(context.Background() /* already expired */, time.Unix(0, 0))
	defer stop()
	r, err = Recall(expired, s, q)
	day33Zero(t, r, err, context.DeadlineExceeded)
	for _, lateErr := range []error{nil, errors.New("late storage error"), ErrNotFound} {
		ctx, cancel := context.WithCancel(context.Background())
		entered, release := make(chan struct{}), make(chan struct{})
		s := &day33Store{get: func(c context.Context, _ Key) (Entry, error) {
			if c != ctx {
				t.Error("context replaced")
			}
			close(entered)
			<-release
			return e, lateErr
		}}
		done := make(chan error, 1)
		go func() {
			response, err := GenerateWithMemory(ctx, s, q, &contextview.Builder{}, day33Model(func(context.Context, []model.Message) (*model.Response, error) {
				t.Error("model after cancellation")
				return nil, nil
			}), day33History())
			if response != nil {
				t.Error("late response")
			}
			done <- err
		}()
		<-entered
		cancel()
		close(release)
		if err := <-done; !errors.Is(err, context.Canceled) {
			t.Fatal(err)
		}
	}
	ctx, cancel = context.WithCancel(context.Background())
	s.get = func(context.Context, Key) (Entry, error) { return e, nil }
	next := day33Model(func(context.Context, []model.Message) (*model.Response, error) {
		cancel()
		return &model.Response{}, errors.New("late model")
	})
	if response, err := GenerateWithMemory(ctx, s, q, &contextview.Builder{}, next, day33History()); response != nil || !errors.Is(err, context.Canceled) {
		t.Fatal(err)
	}
}
func TestDay33StoredSummaryAndConcurrency(t *testing.T) {
	_, q := day33Fixture()
	store := &MemoryStore{}
	view := contextview.CompressedView{View: contextview.View{HistoryMessages: 3}, SummarizedMessages: 2, RetainedMessages: 1, Summary: "记忆"}
	if _, err := SaveSummary(context.Background(), store, q.Key, q.ExpectedSource.ConversationID, q.ExpectedSource.Revision, view); err != nil {
		t.Fatal(err)
	}
	var wg sync.WaitGroup
	for i := 0; i < 16; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			history := day33History()
			_, err := GenerateWithMemory(context.Background(), store, q, contextview.NewBuilder("规则"), day33Model(func(_ context.Context, m []model.Message) (*model.Response, error) {
				m[3].ToolCalls[0].Arguments[0] = '!'
				return &model.Response{}, nil
			}), history)
			if err != nil || history[1].ToolCalls[0].Arguments[0] != '{' {
				t.Errorf("%v or alias", err)
			}
		}()
	}
	wg.Wait()
	q.Key.Scope = "other"
	r, err := Recall(context.Background(), store, q)
	day33Zero(t, r, err, nil)
}
