package contextview

import (
	"context"
	"errors"

	"github.com/linko-zhao/mini-agent-runtime/examples/internal/model"
)

var (
	ErrWindowConfig = errors.New("contextview: builder and positive message budget required")
	ErrWindowBudget = errors.New("contextview: latest user turn exceeds message budget")
)

// Window selects a contiguous suffix of complete user turns for model input.
// maxMessages includes the optional system message; it is NOT a token limit.
// Construct with NewWindow. Configuration is immutable; a nil receiver is unsupported.
type Window struct {
	builder     *Builder
	maxMessages int
}

// WindowView retains View.HistoryMessages as the ORIGINAL history count.
// RetainedMessages and DroppedMessages exclude the optional system message.
type WindowView struct {
	View
	RetainedMessages int
	DroppedMessages  int
}

func NewWindow(builder *Builder, maxMessages int) (*Window, error) {
	if builder == nil || maxMessages <= 0 {
		return nil, ErrWindowConfig
	}
	return &Window{builder: builder, maxMessages: maxMessages}, nil
}

// Build validates ALL history with the Day29 builder before selecting a suffix.
// A user turn runs from a user message to just before the next user message.
// The latest turn is mandatory, even when it contains several tool rounds.
// Errors return zero WindowView; no source history is changed or stored.
func (w *Window) Build(ctx context.Context, history []model.Message) (WindowView, error) {
	if ctx == nil {
		return WindowView{}, ErrContextRequired
	}
	if err := ctx.Err(); err != nil {
		return WindowView{}, err
	}
	if w.builder == nil || w.maxMessages <= 0 {
		return WindowView{}, ErrWindowConfig
	}
	full, err := w.builder.Build(ctx, history)
	if err != nil {
		return WindowView{}, err
	}
	// Day29 adds at most one trusted system message; all history is still owned.
	prefix := len(full.Messages) - full.HistoryMessages
	start := -1
	for i := full.HistoryMessages - 1; i >= 0; i-- {
		if full.Messages[prefix+i].Role != "user" {
			continue
		}
		if prefix+full.HistoryMessages-i > w.maxMessages {
			break
		}
		start = i
	}
	if start < 0 {
		return WindowView{}, ErrWindowBudget
	}
	selected := make([]model.Message, 0, prefix+full.HistoryMessages-start)
	selected = append(selected, full.Messages[:prefix]...)
	selected = append(selected, full.Messages[prefix+start:]...)
	if err := ctx.Err(); err != nil {
		return WindowView{}, err
	}
	return WindowView{
		View:             View{Messages: selected, HistoryMessages: full.HistoryMessages},
		RetainedMessages: full.HistoryMessages - start,
		DroppedMessages:  start,
	}, nil
}

// Generate delegates response/error/cancellation ownership to Day29 Generate.
// Rebuilding the retained history costs an extra validation/copy but keeps the
// existing model boundary unchanged. No Model/ToolBinder implementation is added.
func (w *Window) Generate(ctx context.Context, next model.Model, history []model.Message) (*model.Response, error) {
	view, err := w.Build(ctx, history)
	if err != nil {
		return nil, err
	}
	prefix := len(view.Messages) - view.RetainedMessages
	return w.builder.Generate(ctx, next, view.Messages[prefix:])
}
