package contextview

import (
	"context"
	"errors"
	"strings"

	"github.com/linko-zhao/mini-agent-runtime/internal/model"
)

var (
	ErrContextRequired = errors.New("contextview: context required")
	ErrInvalidHistory  = errors.New("contextview: invalid complete history")
	ErrModelRequired   = errors.New("contextview: model required")
	ErrNilResponse     = errors.New("contextview: nil model response")
)

type Builder struct{ instruction string }
type View struct {
	Messages        []model.Message
	HistoryMessages int
}

func cloneCalls(calls []model.ToolCall) []model.ToolCall {
	if calls == nil {
		return nil
	}

	out := append([]model.ToolCall{}, calls...)
	for i := range out {
		out[i].Arguments = append([]byte(nil), out[i].Arguments...)
	}
	return out
}
func cloneMessages(ms []model.Message) []model.Message {
	if ms == nil {
		return nil
	}
	out := append([]model.Message{}, ms...)
	for i := range out {
		out[i].ToolCalls = cloneCalls(out[i].ToolCalls)
	}
	return out
}
func storeContext(ctx context.Context) error {
	if ctx == nil {
		return ErrContextRequired
	}
	return ctx.Err()
}
func NewBuilder(instruction string) *Builder {
	return &Builder{instruction: instruction}
}
func (b *Builder) Build(ctx context.Context, history []model.Message) (View, error) {
	if err := storeContext(ctx); err != nil {
		return View{}, err
	}
	if len(history) == 0 {
		return View{}, ErrInvalidHistory
	}
	first := history[0]
	if history[0].Role != "user" || first.ToolCallID != "" || len(first.ToolCalls) != 0 {
		return View{}, ErrInvalidHistory
	}
	maxLen := len(history)
	for i := 1; i < len(history); {
		assistant := history[i]
		if assistant.Role != "assistant" || assistant.ToolCallID != "" || len(assistant.ToolCalls) > maxLen-i-1 {
			return View{}, ErrInvalidHistory
		}
		toolsLen := len(assistant.ToolCalls)
		tools := history[i+1 : toolsLen+i+1]
		ids := map[string]bool{}
		for j, call := range assistant.ToolCalls {
			tool := tools[j]
			if strings.TrimSpace(call.ID) == "" || strings.TrimSpace(call.Name) == "" || tool.ToolCallID == "" || tool.Role != "tool" || call.ID != tool.ToolCallID || ids[call.ID] || len(tool.ToolCalls) > 0 {
				return View{}, ErrInvalidHistory
			}
			ids[call.ID] = true
		}
		i = toolsLen + i + 1
	}
	if b.instruction != "" {
		system := model.Message{Role: "system", Content: b.instruction}
		return View{Messages: append([]model.Message{system}, cloneMessages(history)...), HistoryMessages: len(history)}, nil
	}
	return View{Messages: append([]model.Message(nil), cloneMessages(history)...), HistoryMessages: len(history)}, nil
}
func (b *Builder) Generate(ctx context.Context, next model.Model, history []model.Message) (*model.Response, error) {
	v, err := b.Build(ctx, history)
	if err != nil {
		return nil, err
	}
	if next == nil {
		return nil, ErrModelRequired
	}
	r, err := next.Generate(ctx, cloneMessages(v.Messages))
	if ctx.Err() != nil {
		return nil, ctx.Err()
	}
	if err != nil {
		return nil, err
	}
	if r == nil {
		return nil, ErrNilResponse
	}
	return &model.Response{Message: cloneMessages([]model.Message{r.Message})[0], FinishReason: r.FinishReason, Usage: r.Usage}, nil
}
