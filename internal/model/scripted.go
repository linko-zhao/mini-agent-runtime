package model

import (
	"context"
	"encoding/json"
	"errors"
)

// Scripted asks to read a document and uses the result in its final answer.
// It depends only on the message protocol.
type Scripted struct {
	ToolName   string
	DocumentID string
}

func (s Scripted) Generate(ctx context.Context, request Request) (Response, error) {
	if err := ctx.Err(); err != nil {
		return Response{}, err
	}
	switch len(request.Messages) {
	case 1:
		args, err := json.Marshal(struct {
			DocumentID string `json:"document_id"`
		}{DocumentID: s.DocumentID})
		if err != nil {
			return Response{}, err
		}
		return Response{Finish: ToolCall, Message: Message{
			Role: Assistant,
			Call: &Call{ID: "c1", Name: s.ToolName, Arguments: args},
		}}, nil
	case 3:
		proposal, result := request.Messages[1], request.Messages[2]
		if proposal.Role == Assistant && proposal.Call != nil && result.Role == Tool &&
			result.ToolCallID == proposal.Call.ID {
			return Response{Finish: Final, Message: Message{
				Role: Assistant, Content: "安全规范要求：" + result.Content,
			}}, nil
		}
	}
	return Response{}, errors.New("scripted model received unexpected history")
}
