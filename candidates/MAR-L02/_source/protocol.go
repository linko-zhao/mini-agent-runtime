package runtime

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"unicode/utf8"

	"github.com/linko-zhao/mini-agent-runtime/internal/document"
	"github.com/linko-zhao/mini-agent-runtime/internal/model"
)

func documentID(args json.RawMessage) (string, error) {
	d := json.NewDecoder(bytes.NewReader(args))
	malformed := fmt.Errorf("%w: expected a JSON object with exactly one document_id field", ErrProtocol)
	if token, err := d.Token(); err != nil || token != json.Delim('{') {
		return "", malformed
	}
	if field, err := d.Token(); err != nil || field != "document_id" {
		return "", malformed
	}
	value, err := d.Token()
	id, ok := value.(string)
	if err != nil || !ok || id != document.SecurityID {
		return "", fmt.Errorf("%w: invalid document_id", ErrProtocol)
	}
	if token, err := d.Token(); err != nil || token != json.Delim('}') {
		return "", malformed
	}
	if _, err := d.Token(); err != io.EOF {
		return "", malformed
	}
	return id, nil
}

func checkJSONSize(value any, maxBytes int, name string) error {
	encoded, err := json.Marshal(value)
	if err != nil {
		return fmt.Errorf("%w: encode %s: %w", ErrProtocol, name, err)
	}
	if len(encoded) > maxBytes {
		return fmt.Errorf("%w: %s exceeds %d bytes", ErrBudget, name, maxBytes)
	}
	return nil
}

func validateResponse(response model.Response, limit int) error {
	message := response.Message
	// Bound content and raw arguments before JSON encoding or parsing.
	if len(message.Content) > limit || len(message.Role) > limit ||
		len(message.ToolCallID) > limit || len(response.Finish) > limit {
		return fmt.Errorf("%w: response exceeds %d bytes", ErrBudget, limit)
	}
	if call := message.Call; call != nil {
		if len(call.Arguments) > limit || len(call.ID) > limit || len(call.Name) > limit {
			return fmt.Errorf("%w: response exceeds %d bytes", ErrBudget, limit)
		}
		if !utf8.Valid(call.Arguments) || !utf8.ValidString(call.ID) || !utf8.ValidString(call.Name) {
			return fmt.Errorf("%w: proposal contains invalid UTF-8", ErrProtocol)
		}
	}
	if err := checkJSONSize(response, limit, "response"); err != nil {
		return err
	}
	if message.Role != model.Assistant || message.ToolCallID != "" {
		return fmt.Errorf("%w: invalid assistant message", ErrProtocol)
	}
	switch response.Finish {
	case model.Final:
		if message.Call != nil || message.Content == "" || !utf8.ValidString(message.Content) {
			return fmt.Errorf("%w: invalid final message", ErrProtocol)
		}
	case model.ToolCall:
		if message.Call == nil || message.Call.ID == "" || message.Call.Name != document.ToolName ||
			message.Content != "" {
			return fmt.Errorf("%w: invalid tool proposal", ErrProtocol)
		}
	default:
		return fmt.Errorf("%w: unsupported finish %q", ErrProtocol, response.Finish)
	}
	return nil
}

func cloneMessage(message model.Message) model.Message {
	if message.Call != nil {
		call := *message.Call
		call.Arguments = bytes.Clone(call.Arguments)
		message.Call = &call
	}
	return message
}

func newRequest(history []model.Message) model.Request {
	return model.Request{
		Messages: history,
		Tools: []model.ToolDefinition{{
			Name:        document.ToolName,
			Description: "Read the security policy document.",
			Parameters:  json.RawMessage(document.Parameters),
		}},
	}
}
