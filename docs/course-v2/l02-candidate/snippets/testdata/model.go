// Package model defines the runtime's provider-neutral message protocol.
package model

import (
	"context"
	"encoding/json"
)

type Role string

const (
	User      Role = "user"
	Assistant Role = "assistant"
	Tool      Role = "tool"
)

type Finish string

const (
	Final    Finish = "final"
	ToolCall Finish = "tool_call"
	Length   Finish = "length"
)

type Call struct {
	ID        string          `json:"id"`
	Name      string          `json:"name"`
	Arguments json.RawMessage `json:"arguments"`
}

type Message struct {
	Role       Role   `json:"role"`
	Content    string `json:"content,omitempty"`
	Call       *Call  `json:"call,omitempty"`
	ToolCallID string `json:"tool_call_id,omitempty"`
}

type ToolDefinition struct {
	Name        string          `json:"name"`
	Description string          `json:"description"`
	Parameters  json.RawMessage `json:"parameters"`
}

type Request struct {
	Messages []Message        `json:"messages"`
	Tools    []ToolDefinition `json:"tools"`
}

type Response struct {
	Finish  Finish  `json:"finish"`
	Message Message `json:"message"`
}

type Model interface {
	// Generate is synchronous. The response must remain readable while the
	// caller validates and copies it. Implementations should honor ctx.
	Generate(ctx context.Context, request Request) (Response, error)
}
