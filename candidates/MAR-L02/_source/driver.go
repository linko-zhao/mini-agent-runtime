// Package runtime runs the synchronous R0 model and document loop.
package runtime

import (
	"context"
	"fmt"
	"time"
	"unicode/utf8"

	"github.com/linko-zhao/mini-agent-runtime/internal/model"
)

type Limits struct {
	MaxModelCalls      int
	MaxToolCalls       int
	MaxRequestBytes    int
	MaxResponseBytes   int
	MaxToolResultBytes int
	Timeout            time.Duration
}

func DefaultLimits() Limits {
	return Limits{
		MaxModelCalls: 4, MaxToolCalls: 2, MaxRequestBytes: 32 << 10,
		MaxResponseBytes: 8 << 10, MaxToolResultBytes: 4 << 10, Timeout: 5 * time.Second,
	}
}

type Result struct {
	Final         string
	History       []model.Message
	ModelAttempts int
	ToolAttempts  int
}

type Driver struct {
	model model.Model
	read  func(context.Context, string) (string, error)

	limits Limits
}

func New(m model.Model, read func(context.Context, string) (string, error), limits Limits) *Driver {
	return &Driver{model: m, read: read, limits: limits}
}

func (d *Driver) Run(ctx context.Context, input string) (Result, error) {
	var result Result
	limits := d.limits
	if input == "" || !utf8.ValidString(input) {
		return result, fmt.Errorf("%w: expected a non-empty UTF-8 input", ErrInvalidInput)
	}
	if ctx == nil || d.model == nil || d.read == nil || limits.MaxModelCalls <= 0 || limits.MaxToolCalls <= 0 || limits.MaxRequestBytes <= 0 ||
		limits.MaxResponseBytes <= 0 || limits.MaxToolResultBytes <= 0 || limits.Timeout <= 0 {
		return result, fmt.Errorf("%w: expected a context, model, document reader and positive limits", ErrInvalidInput)
	}
	ctx, cancel := context.WithTimeout(ctx, limits.Timeout)
	defer cancel()

	result.History = []model.Message{{Role: model.User, Content: input}}
	seen := make(map[string]struct{})
	for {
		if err := contextError(ctx); err != nil {
			return result, err
		}
		if result.ModelAttempts >= limits.MaxModelCalls {
			return result, fmt.Errorf("%w: model call limit reached", ErrBudget)
		}
		if len(input) > limits.MaxRequestBytes {
			return result, fmt.Errorf("%w: request exceeds %d bytes", ErrBudget, limits.MaxRequestBytes)
		}
		request := newRequest(result.History)
		if err := checkJSONSize(request, limits.MaxRequestBytes, "request"); err != nil {
			return result, err
		}
		request.Messages = make([]model.Message, len(result.History))
		for i, message := range result.History {
			request.Messages[i] = cloneMessage(message)
		}
		if err := contextError(ctx); err != nil {
			return result, err
		}
		result.ModelAttempts++
		response, modelErr := d.model.Generate(ctx, request)
		if err := contextError(ctx); err != nil {
			return result, err
		}
		if modelErr != nil {
			return result, fmt.Errorf("%w: %w", ErrModelFailure, modelErr)
		}
		if err := validateResponse(response, limits.MaxResponseBytes); err != nil {
			return result, err
		}
		message := cloneMessage(response.Message)
		if response.Finish == model.Final {
			if err := contextError(ctx); err != nil {
				return result, err
			}
			result.History = append(result.History, message)
			result.Final = message.Content
			return result, nil
		}

		call := message.Call
		if _, exists := seen[call.ID]; exists {
			return result, fmt.Errorf("%w: duplicate call ID %q", ErrProtocol, call.ID)
		}
		id, err := documentID(call.Arguments)
		if err != nil {
			return result, err
		}
		if result.ToolAttempts >= limits.MaxToolCalls || result.ModelAttempts >= limits.MaxModelCalls {
			return result, fmt.Errorf("%w: tool call requires tool budget and a remaining model call", ErrBudget)
		}
		if err := contextError(ctx); err != nil {
			return result, err
		}
		result.ToolAttempts++
		content, toolErr := d.read(ctx, id)
		if err := contextError(ctx); err != nil {
			return result, err
		}
		if toolErr != nil {
			return result, fmt.Errorf("%w: %w", ErrToolFailure, toolErr)
		}
		if len(content) > limits.MaxToolResultBytes {
			return result, fmt.Errorf("%w: tool result exceeds %d bytes", ErrBudget, limits.MaxToolResultBytes)
		}
		if !utf8.ValidString(content) {
			return result, fmt.Errorf("%w: tool result contains invalid UTF-8", ErrProtocol)
		}
		history := append(result.History, message, model.Message{Role: model.Tool, ToolCallID: call.ID, Content: content})
		if err := checkJSONSize(newRequest(history), limits.MaxRequestBytes, "next request"); err != nil {
			return result, err
		}
		if err := contextError(ctx); err != nil {
			return result, err
		}
		result.History = history
		seen[call.ID] = struct{}{}
	}
}
