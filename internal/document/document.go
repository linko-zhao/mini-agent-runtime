// Package document provides the fixed R0 in-memory document.
package document

import (
	"context"
	"errors"
)

const (
	ToolName     = "read_document"
	SecurityID   = "security-policy"
	SecurityText = "发布前必须由人工审核；工具建议不是执行授权。"
	Parameters   = `{"type":"object","properties":{"document_id":{"const":"security-policy"}},"required":["document_id"],"additionalProperties":false}`
)

func Read(ctx context.Context, id string) (string, error) {
	if err := ctx.Err(); err != nil {
		return "", err
	}
	if id != SecurityID {
		return "", errors.New("unknown document")
	}
	return SecurityText, nil
}
