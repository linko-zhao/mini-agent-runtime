package contextview

import (
	"context"
	"errors"
	"github.com/linko-zhao/mini-agent-runtime/internal/model"
)

var (
	ErrWindowConfig = errors.New("contextview: builder and positive message budget required")
	ErrWindowBudget = errors.New("contextview: latest user turn exceeds message budget")
)

type Window struct {
	builder     *Builder
	maxMessages int
}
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
func (w *Window) Build(ctx context.Context, history []model.Message) (WindowView, error) {
	if err := storeContext(ctx); err != nil {
		return WindowView{}, err
	}
	if w.builder == nil || w.maxMessages <= 0 {
		return WindowView{}, ErrWindowConfig
	}
	_, err := w.builder.Build(ctx, history)
	if err != nil {
		return WindowView{}, err
	}
	msgsLen := len(history)
	results := []model.Message{}
	for l := 0 ; l < msgsLen; {
		toolLen := len(history[l].ToolCalls)
		if len(results)+toolLen+1 > w.maxMessages {
			return WindowView{}, ErrWindowBudget
		}
		results = append(results, history[l:toolLen+l+1]...)
		l = toolLen+l+1
	}
	nv := View{ Messages: results, HistoryMessages: len(results) }
	return WindowView{View: nv, RetainedMessages: len(results), DroppedMessages: msgsLen-len(results)}, nil
}
func (w *Window) Generate(ctx context.Context, next model.Model, history []model.Message) (*model.Response, error) {
	if w.builder == nil || w.maxMessages <= 0 {
		return nil, ErrWindowConfig
	}
	v, err := w.Build(ctx, history)
	if err != nil {
		return nil, err
	}
	return w.builder.Generate(ctx, next, v.Messages)
}
