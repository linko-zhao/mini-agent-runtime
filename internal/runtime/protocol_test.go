package runtime

import (
	"encoding/json"
	"errors"
	"testing"

	"github.com/linko-zhao/mini-agent-runtime/internal/document"
)

func TestDocumentID(t *testing.T) {
	for _, tc := range []struct {
		name    string
		args    string
		wantErr error
	}{
		{"whitespace", " { \"document_id\": \"security-policy\" } \n", nil},
		{"escaped exact key and value", `{"document_\u0069d":"security-\u0070olicy"}`, nil},
		{"duplicate escaped key", `{"document_id":"security-policy","document_\u0069d":"security-policy"}`, ErrProtocol},
		{"object value", `{"document_id":{"id":"security-policy"}}`, ErrProtocol},
		{"wrong document", `{"document_id":"security-policy "}`, ErrProtocol},
		{"trailing token", `{"document_id":"security-policy"} {}`, ErrProtocol},
	} {
		t.Run(tc.name, func(t *testing.T) {
			id, err := documentID(json.RawMessage(tc.args))
			if !errors.Is(err, tc.wantErr) || (err == nil && id != document.SecurityID) || (err != nil && id != "") {
				t.Fatalf("id=%q err=%v, want error=%v", id, err, tc.wantErr)
			}
		})
	}
}
