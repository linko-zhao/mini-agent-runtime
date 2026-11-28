// Package contextview builds model input without rewriting runtime history.
package contextview

import (
	"context"
	"encoding/json"
	"errors"
	"strings"

	"github.com/linko-zhao/mini-agent-runtime/examples/internal/model"
)

var (
	ErrContextRequired = errors.New("contextview: context required")
	ErrInvalidHistory  = errors.New("contextview: invalid complete history")
	ErrModelRequired   = errors.New("contextview: model required")
	ErrNilResponse     = errors.New("contextview: nil model response")
)

// Builder holds only a trusted host instruction. Zero value means no instruction.
// Safe to share for concurrent reads; caller-owned inputs must not mutate during a call.
type Builder struct{ instruction string }

// View is an owned model input, not Run.State, a checkpoint or a memory record.
type View struct {
	Messages        []model.Message
	HistoryMessages int
}

// NewBuilder preserves instruction literally; no interpolation or normalization.
func NewBuilder(instruction string) *Builder { return &Builder{instruction: instruction} }

// Build accepts complete user/assistant/tool history, with each tool batch
// followed immediately by all tool results in call order. IDs need only be
// unique within a batch. It never changes, truncates or stores the source.
func (b *Builder) Build(ctx context.Context, history []model.Message) (View, error) {
	if ctx == nil {
		return View{}, ErrContextRequired
	}
	if err := ctx.Err(); err != nil {
		return View{}, err
	}
	if len(history) == 0 || history[0].Role != "user" {
		return View{}, ErrInvalidHistory
	}
	for i := 0; i < len(history); i++ {
		m := history[i]
		if m.ToolCallID != "" || (m.Role != "user" && m.Role != "assistant") ||
			(m.Role != "assistant" && len(m.ToolCalls) != 0) {
			return View{}, ErrInvalidHistory
		}
		seen := make(map[string]bool, len(m.ToolCalls))
		for j, call := range m.ToolCalls {
			if strings.TrimSpace(call.ID) == "" || strings.TrimSpace(call.Name) == "" ||
				seen[call.ID] || i+j+1 >= len(history) {
				return View{}, ErrInvalidHistory
			}
			seen[call.ID] = true
			result := history[i+j+1]
			if result.Role != "tool" || result.ToolCallID != call.ID || len(result.ToolCalls) != 0 {
				return View{}, ErrInvalidHistory
			}
		}
		i += len(m.ToolCalls)
	}
	view := View{Messages: make([]model.Message, 0, len(history)+1), HistoryMessages: len(history)}
	if b.instruction != "" {
		view.Messages = append(view.Messages, model.Message{Role: "system", Content: b.instruction})
	}
	for _, m := range history {
		view.Messages = append(view.Messages, cloneMessage(m))
	}
	if err := ctx.Err(); err != nil {
		return View{}, err
	}
	return view, nil
}

// Generate is an explicit host adapter, NOT model.Model or a ToolBinder.
// The host still binds tools on next before using it. No Agent API is replaced.
func (b *Builder) Generate(ctx context.Context, next model.Model, history []model.Message) (*model.Response, error) {
	view, err := b.Build(ctx, history)
	if err != nil {
		return nil, err
	}
	if next == nil {
		return nil, ErrModelRequired
	}
	if err := ctx.Err(); err != nil {
		return nil, err
	}
	response, err := next.Generate(ctx, view.Messages)
	if cancelled := ctx.Err(); cancelled != nil {
		return nil, cancelled
	}
	if err != nil {
		return nil, err
	}
	if response == nil {
		return nil, ErrNilResponse
	}
	owned := *response
	owned.Message = cloneMessage(response.Message)
	return &owned, nil
}

func cloneMessage(m model.Message) model.Message {
	if m.ToolCalls != nil {
		calls := make([]model.ToolCall, len(m.ToolCalls))
		for i, call := range m.ToolCalls {
			calls[i] = call
			if call.Arguments != nil {
				calls[i].Arguments = append(json.RawMessage{}, call.Arguments...)
			}
		}
		m.ToolCalls = calls
	}
	return m
}
