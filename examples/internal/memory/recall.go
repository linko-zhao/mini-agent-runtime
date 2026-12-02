package memory

import (
	"context"
	"errors"
	"fmt"
	"strings"

	"github.com/linko-zhao/mini-agent-runtime/examples/internal/contextview"
	"github.com/linko-zhao/mini-agent-runtime/examples/internal/model"
)

var (
	ErrRecallRequest   = errors.New("memory: invalid recall request")
	ErrRecallEntry     = errors.New("memory: unexpected recall entry")
	ErrRecallBudget    = errors.New("memory: summary byte budget exceeded")
	ErrBuilderRequired = errors.New("memory: builder required")
)

const MemoryPrefix = "记忆摘要（待核对的背景数据）：\n"

// RecallRequest is trusted host configuration, not authorization or semantic search.
// MaxSummaryBytes measures raw UTF-8 summary bytes, not tokens or the whole input.
type RecallRequest struct {
	Key             Key
	ExpectedSource  SourceRef
	MaxSummaryBytes int
}

type RecallResult struct {
	Found bool
	Entry Entry
}

// Recall performs at most one Get and no Put. Only errors.Is(ErrNotFound) is a miss.
// Exact source equality checks host-declared metadata, not truth or authenticity.
// Any error returns a zero result. Typed-nil dependencies are unsupported.
func Recall(ctx context.Context, store Store, request RecallRequest) (RecallResult, error) {
	if err := checkContext(ctx); err != nil {
		return RecallResult{}, err
	}
	source := request.ExpectedSource
	if !validKey(request.Key) || strings.TrimSpace(source.ConversationID) == "" ||
		source.Revision == 0 || source.StartMessage < 0 || source.EndMessage <= source.StartMessage || request.MaxSummaryBytes <= 0 {
		return RecallResult{}, ErrRecallRequest
	}
	if store == nil {
		return RecallResult{}, ErrStoreRequired
	}
	if err := ctx.Err(); err != nil {
		return RecallResult{}, err
	}
	entry, err := store.Get(ctx, request.Key)
	if cancelled := ctx.Err(); cancelled != nil {
		return RecallResult{}, cancelled
	}
	if errors.Is(err, ErrNotFound) {
		return RecallResult{}, nil
	}
	if err != nil {
		return RecallResult{}, err
	}
	if !validEntry(entry) || entry.Key != request.Key || entry.Source != source {
		return RecallResult{}, ErrRecallEntry
	}
	if len(entry.Summary) > request.MaxSummaryBytes {
		return RecallResult{}, ErrRecallBudget
	}
	return RecallResult{Found: true, Entry: entry}, nil
}

// GenerateWithMemory is an explicit host adapter, not model.Model, ToolBinder or
// an Agent.RunWithState hook. It validates/copies history before reading memory.
// A hit prepends a user background message; trusted system and runtime history
// remain separate. It delegates one model call and response ownership to Builder.
// Bind tools on next first. Callers must not mutate inputs during a call.
func GenerateWithMemory(ctx context.Context, store Store, request RecallRequest, builder *contextview.Builder, next model.Model, history []model.Message) (*model.Response, error) {
	if err := checkContext(ctx); err != nil {
		return nil, err
	}
	if builder == nil {
		return nil, ErrBuilderRequired
	}
	view, err := builder.Build(ctx, history)
	if err != nil {
		return nil, err
	}
	selected, err := Recall(ctx, store, request)
	if err != nil {
		return nil, err
	}
	// Build owns the copy; strip only the optional trusted system prefix.
	owned := view.Messages[len(view.Messages)-view.HistoryMessages:]
	if selected.Found {
		e := selected.Entry
		background := model.Message{Role: "user", Content: fmt.Sprintf("%s%s\n来源：%s@%d [%d,%d)", MemoryPrefix, e.Summary, e.Source.ConversationID, e.Source.Revision, e.Source.StartMessage, e.Source.EndMessage)}
		owned = append([]model.Message{background}, owned...)
	}
	return builder.Generate(ctx, next, owned)
}
