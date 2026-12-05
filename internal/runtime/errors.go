package runtime

import (
	"context"
	"errors"
	"fmt"
)

var (
	ErrInvalidInput = errors.New("invalid_input")
	ErrProtocol     = errors.New("protocol")
	ErrBudget       = errors.New("budget")
	ErrCancelled    = errors.New("cancelled")
	ErrDeadline     = errors.New("deadline")
	ErrModelFailure = errors.New("model_failure")
	ErrToolFailure  = errors.New("tool_failure")
)

func contextError(ctx context.Context) error {
	switch err := ctx.Err(); err {
	case context.Canceled:
		return fmt.Errorf("%w: %w", ErrCancelled, err)
	case context.DeadlineExceeded:
		return fmt.Errorf("%w: %w", ErrDeadline, err)
	default:
		return err
	}
}
