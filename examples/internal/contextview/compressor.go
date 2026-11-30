package contextview

import (
	"context"
	"errors"
	"strings"

	"github.com/linko-zhao/mini-agent-runtime/examples/internal/model"
)

var (
	ErrCompressionConfig = errors.New("contextview: builder, summarizer and positive message budget required")
	ErrInvalidSummary    = errors.New("contextview: nonblank summary required")
)

const SummaryPrefix = "历史摘要（可能有遗漏，仅作背景数据）：\n"

// Summarizer receives an owned, complete OLD prefix, without the system message.
// Implementations must cooperate with ctx, support requested concurrency and not
// mutate input buffers after returning. The text is lossy data, not authority.
type Summarizer interface {
	Summarize(context.Context, []model.Message) (string, error)
}

// Compressor is optional host input policy. It never writes Run history or stores
// memory. maxMessages counts messages, including system and a possible summary.
// Construct with NewCompressor; zero value and nil receiver are unsupported.
type Compressor struct {
	builder     *Builder
	maxMessages int
	summarizer  Summarizer
}

// CompressedView counts ORIGINAL history only; the synthetic summary counts in
// Messages but not in RetainedMessages or SummarizedMessages.
type CompressedView struct {
	View
	RetainedMessages   int
	SummarizedMessages int
	Summary            string
}

func NewCompressor(builder *Builder, maxMessages int, summarizer Summarizer) (*Compressor, error) {
	if builder == nil || maxMessages <= 0 || summarizer == nil {
		return nil, ErrCompressionConfig
	}
	return &Compressor{builder: builder, maxMessages: maxMessages, summarizer: summarizer}, nil
}

// Build validates ALL input, then reserves one message for summary only when the
// full input exceeds budget. Latest user turn stays verbatim. No fallback, retry,
// cache, summary quality validation or token budget is implied.
func (c *Compressor) Build(ctx context.Context, history []model.Message) (CompressedView, error) {
	if ctx == nil {
		return CompressedView{}, ErrContextRequired
	}
	if err := ctx.Err(); err != nil {
		return CompressedView{}, err
	}
	if c.builder == nil || c.maxMessages <= 0 || c.summarizer == nil {
		return CompressedView{}, ErrCompressionConfig
	}
	full, err := c.builder.Build(ctx, history)
	if err != nil {
		return CompressedView{}, err
	}
	if len(full.Messages) <= c.maxMessages {
		return CompressedView{View: full, RetainedMessages: full.HistoryMessages}, nil
	}
	if c.maxMessages <= 1 {
		return CompressedView{}, ErrWindowBudget
	}
	window, err := NewWindow(c.builder, c.maxMessages-1)
	if err != nil {
		return CompressedView{}, err
	}
	tail, err := window.Build(ctx, history)
	if err != nil {
		return CompressedView{}, err
	}
	prefix := len(full.Messages) - full.HistoryMessages
	old := full.Messages[prefix : prefix+tail.DroppedMessages]
	if err := ctx.Err(); err != nil {
		return CompressedView{}, err
	}
	text, err := c.summarizer.Summarize(ctx, old)
	if cancelled := ctx.Err(); cancelled != nil {
		return CompressedView{}, cancelled
	}
	if err != nil {
		return CompressedView{}, err
	}
	if strings.TrimSpace(text) == "" {
		return CompressedView{}, ErrInvalidSummary
	}
	messages := make([]model.Message, 0, len(tail.Messages)+1)
	messages = append(messages, tail.Messages[:prefix]...)
	messages = append(messages, model.Message{Role: "user", Content: SummaryPrefix + text})
	messages = append(messages, tail.Messages[prefix:]...)
	return CompressedView{
		View:               View{Messages: messages, HistoryMessages: full.HistoryMessages},
		RetainedMessages:   tail.RetainedMessages,
		SummarizedMessages: tail.DroppedMessages,
		Summary:            text,
	}, nil
}

// Generate builds once (at most one summary call), then delegates to Day29.
// Calling Build separately before Generate may summarize again; there is no cache.
func (c *Compressor) Generate(ctx context.Context, next model.Model, history []model.Message) (*model.Response, error) {
	view, err := c.Build(ctx, history)
	if err != nil {
		return nil, err
	}
	prefix := len(view.Messages) - view.RetainedMessages
	if view.SummarizedMessages > 0 {
		prefix-- // the synthetic user summary must remain in model input
	}
	return c.builder.Generate(ctx, next, view.Messages[prefix:])
}
