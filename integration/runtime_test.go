package integration

import (
	"context"
	"encoding/json"
	"errors"
	"reflect"
	"strings"
	"sync"
	"testing"
	"time"

	"github.com/linko-zhao/mini-agent-runtime/internal/document"
	"github.com/linko-zhao/mini-agent-runtime/internal/model"
	"github.com/linko-zhao/mini-agent-runtime/internal/runtime"
)

const (
	question = "Agent 安全规范要求什么？"
	args     = `{"document_id":"security-policy"}`
)

type modelFunc func(context.Context, model.Request) (model.Response, error)

func (f modelFunc) Generate(ctx context.Context, request model.Request) (model.Response, error) {
	return f(ctx, request)
}

func proposal(id string) model.Response {
	return model.Response{Finish: model.ToolCall, Message: model.Message{
		Role: model.Assistant,
		Call: &model.Call{ID: id, Name: document.ToolName, Arguments: json.RawMessage(args)},
	}}
}

func final(content string) model.Response {
	return model.Response{Finish: model.Final, Message: model.Message{Role: model.Assistant, Content: content}}
}

func requireOutcome(t *testing.T, result runtime.Result, err, wantErr error, modelCount, toolCount, historyLen int) {
	t.Helper()
	if !errors.Is(err, wantErr) || result.ModelAttempts != modelCount ||
		result.ToolAttempts != toolCount || len(result.History) != historyLen {
		t.Fatalf("got error=%v result=%+v, want error=%v attempts=%d/%d history=%d",
			err, result, wantErr, modelCount, toolCount, historyLen)
	}
	if wantErr != nil && result.Final != "" {
		t.Fatalf("failed run returned final %q", result.Final)
	}
}

func TestR0X01A_ReadDocument(t *testing.T) {
	script := model.Scripted{ToolName: document.ToolName, DocumentID: document.SecurityID}
	for _, tc := range []struct {
		name    string
		fixture string
	}{
		{"actual", "发布前必须由人工审核；工具建议不是执行授权。"},
		{"changed", "仅允许从受控环境发布。"},
	} {
		t.Run(tc.name, func(t *testing.T) {
			want := []model.Message{
				{Role: model.User, Content: question},
				proposal("c1").Message,
				{Role: model.Tool, Content: tc.fixture, ToolCallID: "c1"},
			}
			var requests []model.Request
			var reads []string
			driver := runtime.New(modelFunc(func(ctx context.Context, request model.Request) (model.Response, error) {
				requests = append(requests, request)
				return script.Generate(ctx, request)
			}), func(ctx context.Context, id string) (string, error) {
				reads = append(reads, id)
				content, err := document.Read(ctx, id)
				if tc.name == "changed" && err == nil {
					content = tc.fixture
				}
				return content, err
			}, runtime.DefaultLimits())
			result, err := driver.Run(t.Context(), question)
			requireOutcome(t, result, err, nil, 2, 1, 4)

			wantFinal := "安全规范要求：" + tc.fixture
			if !reflect.DeepEqual(reads, []string{document.SecurityID}) || result.Final != wantFinal ||
				!reflect.DeepEqual(result.History, append(want, final(wantFinal).Message)) {
				t.Fatalf("unexpected trace: reads=%v result=%+v", reads, result)
			}
			if !reflect.DeepEqual(requests[0].Messages, want[:1]) || !reflect.DeepEqual(requests[1].Messages, want) {
				t.Fatalf("unexpected messages: %+v", requests)
			}
			for _, request := range requests {
				if len(request.Tools) != 1 || request.Tools[0].Name != document.ToolName ||
					string(request.Tools[0].Parameters) != document.Parameters {
					t.Fatalf("unexpected definition: %+v", request.Tools)
				}
			}
		})
	}
}

func TestR0X01B_DirectFinal(t *testing.T) {
	driver := runtime.New(modelFunc(func(context.Context, model.Request) (model.Response, error) {
		return final("direct answer"), nil
	}), unexpectedRead(t), runtime.DefaultLimits())
	result, err := driver.Run(t.Context(), question)
	requireOutcome(t, result, err, nil, 1, 0, 2)
	if result.Final != "direct answer" || result.History[1] != final("direct answer").Message {
		t.Fatalf("unexpected final: %+v", result)
	}
}

func unexpectedRead(t *testing.T) func(context.Context, string) (string, error) {
	t.Helper()
	return func(context.Context, string) (string, error) {
		t.Fatal("unexpected document read")
		return "", nil
	}
}

func TestR0X02_InvalidProposal(t *testing.T) {
	cases := []struct {
		name   string
		change func(*model.Response)
	}{
		{"unknown tool", func(r *model.Response) { r.Message.Call.Name = "other" }},
		{"empty ID", func(r *model.Response) { r.Message.Call.ID = "" }},
		{"invalid ID UTF-8", func(r *model.Response) { r.Message.Call.ID = "\xff" }},
		{"missing call", func(r *model.Response) { r.Message.Call = nil }},
		{"role", func(r *model.Response) { r.Message.Role = model.User }},
		{"length", func(r *model.Response) { r.Finish = model.Length }},
		{"unknown finish", func(r *model.Response) { r.Finish = "unknown" }},
		{"mixed tool text", func(r *model.Response) { r.Message.Content = "text" }},
		{"wrong tool result ID", func(r *model.Response) { r.Message.ToolCallID = "wrong" }},
		{"final with call", func(r *model.Response) { r.Finish = model.Final; r.Message.Content = "answer" }},
		{"empty final", func(r *model.Response) { *r = final("") }},
		{"invalid final UTF-8", func(r *model.Response) { *r = final("\xff") }},
	}
	for _, tc := range cases {
		t.Run(tc.name, func(t *testing.T) {
			response := proposal("c1")
			tc.change(&response)
			assertInvalidResponse(t, response)
		})
	}
	for name, value := range map[string]string{
		"unknown document":  `{"document_id":"other"}`,
		"unknown field":     `{"document_id":"security-policy","other":0}`,
		"duplicate field":   `{"document_id":"security-policy","document_id":"security-policy"}`,
		"escaped duplicate": `{"document_id":"security-policy","document_\u0069d":"security-policy"}`,
		"case sensitivity":  `{"Document_ID":"security-policy"}`,
		"missing field":     `{}`,
		"null value":        `{"document_id":null}`,
		"null object":       `null`,
		"wrong type":        `{"document_id":["security-policy"]}`,
		"extra value":       args + " null",
		"malformed":         `{"document_id":`,
		"invalid UTF-8":     "{\"document_id\":\"\xff\"}",
	} {
		t.Run(name, func(t *testing.T) {
			response := proposal("c1")
			response.Message.Call.Arguments = json.RawMessage(value)
			assertInvalidResponse(t, response)
		})
	}
}

func assertInvalidResponse(t *testing.T, response model.Response) {
	t.Helper()
	driver := runtime.New(modelFunc(func(context.Context, model.Request) (model.Response, error) {
		return response, nil
	}), unexpectedRead(t), runtime.DefaultLimits())
	result, err := driver.Run(t.Context(), question)
	requireOutcome(t, result, err, runtime.ErrProtocol, 1, 0, 1)
}

func TestR0X02_DuplicateID(t *testing.T) {
	driver := runtime.New(modelFunc(func(context.Context, model.Request) (model.Response, error) {
		return proposal("c1"), nil
	}), document.Read, runtime.DefaultLimits())
	result, err := driver.Run(t.Context(), question)
	requireOutcome(t, result, err, runtime.ErrProtocol, 2, 1, 3)
	if result.History[2].ToolCallID != "c1" {
		t.Fatalf("unexpected history: %+v", result.History)
	}
}

func TestR0X03_CallBudgets(t *testing.T) {
	for _, tc := range []struct {
		name                 string
		models, tools        int
		wantModels, wantTool int
	}{
		{"no next model", 1, 2, 1, 0},
		{"tool exhausted", 4, 1, 2, 1},
		{"bounded repeated calls", 4, 2, 3, 2},
		{"model exhausted after pairs", 2, 3, 2, 1},
	} {
		t.Run(tc.name, func(t *testing.T) {
			limits := runtime.DefaultLimits()
			limits.MaxModelCalls, limits.MaxToolCalls = tc.models, tc.tools
			reads := 0
			driver := runtime.New(modelFunc(func(_ context.Context, request model.Request) (model.Response, error) {
				return proposal(strings.Repeat("x", len(request.Messages))), nil
			}), func(ctx context.Context, id string) (string, error) {
				reads++
				if reads > tc.wantTool {
					t.Fatal("read started after budget expired")
				}
				return document.Read(ctx, id)
			}, limits)
			result, err := driver.Run(t.Context(), question)
			requireOutcome(t, result, err, runtime.ErrBudget, tc.wantModels, tc.wantTool, 1+2*tc.wantTool)
			if reads != tc.wantTool {
				t.Fatalf("reads=%d want %d", reads, tc.wantTool)
			}
		})
	}
}

func TestR0X04_ByteBudgets(t *testing.T) {
	script := model.Scripted{ToolName: document.ToolName, DocumentID: document.SecurityID}
	initial := []model.Message{{Role: model.User, Content: question}}
	complete := append(append([]model.Message{}, initial...), proposal("c1").Message,
		model.Message{Role: model.Tool, Content: document.SecurityText, ToolCallID: "c1"})

	requestBytes := func(messages []model.Message) int {
		t.Helper()
		return jsonSize(t, model.Request{Messages: messages, Tools: []model.ToolDefinition{{
			Name: document.ToolName, Description: "Read the security policy document.",
			Parameters: json.RawMessage(document.Parameters),
		}}})
	}
	for _, tc := range []struct {
		name                  string
		limit                 func(*runtime.Limits, int)
		exact                 int
		failModels, failTools int
		useDirect             bool
	}{
		{"initial request", func(l *runtime.Limits, n int) { l.MaxRequestBytes = n }, requestBytes(initial), 0, 0, true},
		{"response", func(l *runtime.Limits, n int) { l.MaxResponseBytes = n }, jsonSize(t, final("<answer>")), 1, 0, true},
		{"tool result", func(l *runtime.Limits, n int) { l.MaxToolResultBytes = n }, len(document.SecurityText), 1, 1, false},
		{"next request", func(l *runtime.Limits, n int) { l.MaxRequestBytes = n }, requestBytes(complete), 1, 1, false},
	} {
		t.Run(tc.name, func(t *testing.T) {
			var generator model.Model = script
			if tc.useDirect {
				generator = modelFunc(func(context.Context, model.Request) (model.Response, error) {
					return final("<answer>"), nil
				})
			}
			limits := runtime.DefaultLimits()
			tc.limit(&limits, tc.exact)
			result, err := runtime.New(generator, document.Read, limits).Run(t.Context(), question)
			if tc.useDirect {
				requireOutcome(t, result, err, nil, 1, 0, 2)
			} else {
				requireOutcome(t, result, err, nil, 2, 1, 4)
			}
			tc.limit(&limits, tc.exact-1)
			result, err = runtime.New(generator, document.Read, limits).Run(t.Context(), question)
			requireOutcome(t, result, err, runtime.ErrBudget, tc.failModels, tc.failTools, 1)
		})
	}
}

func jsonSize(t *testing.T, value any) int {
	t.Helper()
	encoded, err := json.Marshal(value)
	if err != nil {
		t.Fatal(err)
	}
	return len(encoded)
}

func TestR0X05_Cancellation(t *testing.T) {
	for _, stage := range []string{"before model", "inside model", "inside tool"} {
		t.Run(stage, func(t *testing.T) {
			ctx, cancel := context.WithCancel(t.Context())
			defer cancel()
			entered := make(chan struct{})
			done := make(chan struct{})
			if stage == "before model" {
				cancel()
			} else {
				go func() {
					defer close(done)
					select {
					case <-entered:
						cancel()
					case <-ctx.Done():
					}
				}()
			}
			modelCalls, toolCalls := 0, 0
			driver := runtime.New(modelFunc(func(ctx context.Context, _ model.Request) (model.Response, error) {
				modelCalls++
				if stage == "inside model" {
					close(entered)
					<-ctx.Done()
					return final("discarded"), errors.New("also discarded")
				}
				return proposal("c1"), nil
			}), func(ctx context.Context, _ string) (string, error) {
				toolCalls++
				if stage == "inside tool" {
					close(entered)
					<-ctx.Done()
				}
				return "discarded", errors.New("also discarded")
			}, runtime.DefaultLimits())
			result, err := driver.Run(ctx, question)
			switch stage {
			case "before model":
				requireOutcome(t, result, err, runtime.ErrCancelled, 0, 0, 1)
			case "inside model":
				requireOutcome(t, result, err, runtime.ErrCancelled, 1, 0, 1)
			case "inside tool":
				requireOutcome(t, result, err, runtime.ErrCancelled, 1, 1, 1)
			}
			if stage != "before model" {
				<-done
			}
			if !errors.Is(err, context.Canceled) || modelCalls != result.ModelAttempts || toolCalls != result.ToolAttempts {
				t.Fatalf("unexpected cancellation: %v (observed calls %d/%d)", err, modelCalls, toolCalls)
			}
		})
	}
}

func TestR0X05_Deadline(t *testing.T) {
	limits := runtime.DefaultLimits()
	limits.Timeout = 20 * time.Millisecond
	script := modelFunc(func(ctx context.Context, _ model.Request) (model.Response, error) {
		<-ctx.Done()
		return proposal("c1"), nil
	})
	result, err := runtime.New(script, unexpectedRead(t), limits).Run(t.Context(), question)
	if result.ModelAttempts == 0 {
		// A loaded runner can observe the deadline before entering Generate.
		requireOutcome(t, result, err, runtime.ErrDeadline, 0, 0, 1)
	} else {
		requireOutcome(t, result, err, runtime.ErrDeadline, 1, 0, 1)
	}
	if !errors.Is(err, context.DeadlineExceeded) {
		t.Fatalf("missing deadline cause: %v", err)
	}
}

func TestR0X05_DependencyFailures(t *testing.T) {
	cause := errors.New("dependency unavailable")
	t.Run("model", func(t *testing.T) {
		script := modelFunc(func(context.Context, model.Request) (model.Response, error) {
			return proposal("unused"), cause
		})
		result, err := runtime.New(script, unexpectedRead(t), runtime.DefaultLimits()).Run(t.Context(), question)
		requireOutcome(t, result, err, runtime.ErrModelFailure, 1, 0, 1)
		if !errors.Is(err, cause) {
			t.Fatalf("missing dependency cause: %v", err)
		}
	})
	for _, tc := range []struct {
		name    string
		content string
		readErr error
		wantErr error
	}{
		{"tool error", "", cause, runtime.ErrToolFailure},
		{"invalid tool UTF-8", "\xff", nil, runtime.ErrProtocol},
	} {
		t.Run(tc.name, func(t *testing.T) {
			script := modelFunc(func(_ context.Context, request model.Request) (model.Response, error) {
				if len(request.Messages) != 1 {
					t.Fatal("model called after tool failure")
				}
				return proposal("c1"), nil
			})
			result, err := runtime.New(script, func(context.Context, string) (string, error) {
				return tc.content, tc.readErr
			}, runtime.DefaultLimits()).Run(t.Context(), question)
			requireOutcome(t, result, err, tc.wantErr, 1, 1, 1)
			if tc.readErr != nil && !errors.Is(err, tc.readErr) {
				t.Fatalf("missing dependency cause: %v", err)
			}
		})
	}
}

func TestInvalidInputAndLimits(t *testing.T) {
	script := modelFunc(func(context.Context, model.Request) (model.Response, error) {
		t.Fatal("unexpected model call")
		return model.Response{}, nil
	})
	for _, input := range []string{"", "\xff"} {
		result, err := runtime.New(script, unexpectedRead(t), runtime.DefaultLimits()).Run(t.Context(), input)
		requireOutcome(t, result, err, runtime.ErrInvalidInput, 0, 0, 0)
	}
	result, err := runtime.New(script, unexpectedRead(t), runtime.Limits{}).Run(t.Context(), question)
	requireOutcome(t, result, err, runtime.ErrInvalidInput, 0, 0, 0)
}

func TestR0X06_MessageAndRunOwnership(t *testing.T) {
	first := proposal("c1")
	script := modelFunc(func(_ context.Context, request model.Request) (model.Response, error) {
		if request.Messages[0].Content != question || string(request.Tools[0].Parameters) != document.Parameters {
			return model.Response{}, errors.New("aliased input or tool definition")
		}
		request.Messages[0].Content = "mutated input"
		request.Tools[0].Parameters[0] = '!'
		if len(request.Messages) == 1 {
			return first, nil
		}
		call := request.Messages[1].Call
		call.ID, call.Arguments[0] = "mutated ID", '!'
		return final(request.Messages[2].Content), nil
	})
	driver := runtime.New(script, document.Read, runtime.DefaultLimits())
	var workers sync.WaitGroup
	for range 12 {
		workers.Go(func() {
			result, err := driver.Run(t.Context(), question)
			if err != nil || result.Final != document.SecurityText || result.ModelAttempts != 2 ||
				result.ToolAttempts != 1 || len(result.History) != 4 {
				t.Errorf("concurrent run failed: result=%+v err=%v", result, err)
				return
			}
			call := result.History[1].Call
			if result.History[0].Content != question || call.ID != "c1" || string(call.Arguments) != args {
				t.Errorf("aliased returned message: %+v", result.History)
				return
			}
			result.History[0].Content = "mutated result input"
			call.ID, call.Arguments[0] = "mutated result ID", '?'
		})
	}
	workers.Wait()
	if first.Message.Call.ID != "c1" || string(first.Message.Call.Arguments) != args {
		t.Fatalf("aliased model response: %+v", first.Message.Call)
	}
	result, err := driver.Run(t.Context(), question)
	requireOutcome(t, result, err, nil, 2, 1, 4)
}
