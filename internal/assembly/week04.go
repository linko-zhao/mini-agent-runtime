package assembly

import (
	"context"
	"errors"

	"github.com/linko-zhao/mini-agent-runtime/internal/model"
	"github.com/linko-zhao/mini-agent-runtime/internal/runstate"
)

var ErrWeek04ExecutorRequired = errors.New("assembly: week04 executor required")

// ToolBatchExecutor is the host's actual I/O boundary, not an outcome lookup.
// It must cooperate with ctx and return results in original call order.
type ToolBatchExecutor func(context.Context, []model.ToolCall) ([]model.Message, error)

type Week04Host struct {
	run     *runstate.Run
	gate    *runstate.PauseGate
	execute ToolBatchExecutor
}

// Week04Report retains the completed teaching stages even on error. Payload is
// encoded data, NOT a saved receipt. ExecutionErr is retained after reconciliation.
type Week04Report struct {
	Pause        runstate.PauseSnapshot
	Payload      []byte
	State        runstate.State
	ExecutionErr error
	Reconciled   bool
}

func BuildWeek04(ctx context.Context, runID, input string, maxSteps int, execute ToolBatchExecutor) (*Week04Host, error) {
	run, err := runstate.NewRun(ctx, runID, input, maxSteps)
	if err != nil {
		return nil, err
	}
	if execute == nil {
		return nil, ErrWeek04ExecutorRequired
	}
	gate, err := runstate.NewPauseGate(run)
	if err != nil {
		return nil, err
	}
	return &Week04Host{run: run, gate: gate, execute: execute}, nil
}
func (h *Week04Host) Gate() *runstate.PauseGate {
	return h.gate
}
func (h *Week04Host) Continue(decision runstate.ApprovalDecision, queryCtx context.Context, source runstate.ToolOutcomeSource) (Week04Report, error) {
	if _, err := h.gate.Decide(decision); err != nil {
		return Week04Report{State: h.run.Snapshot()}, err
	}
	ps, err := h.gate.PauseSnapshot()
	if err != nil {
		return Week04Report{Pause: ps, State: h.run.Snapshot()}, err
	}
	payload, encErr := runstate.EncodePauseSnapshot(ps)
	_, decErr := runstate.DecodePauseSnapshot(payload)
	if encErr != nil || decErr != nil {
		return Week04Report{Pause: ps, State: h.run.Snapshot(), Payload: payload}, err
	}
	next, err := h.gate.ResolveDecision(decision.RunID, decision.RequestID)
	if err != nil {
		return Week04Report{Pause: ps, State: h.run.Snapshot(), Payload: payload}, err
	}
	if decision.Outcome == runstate.DecisionReject && next.Phase == runstate.Failed {
		return Week04Report{Pause: ps, State: next, Payload: payload}, nil
	}
	if err := h.run.Context(); err != nil {
		s, applyErr := h.gate.Apply(runstate.Event{Kind: runstate.Cancel})
		return Week04Report{Pause: ps, State: s, Payload: payload}, applyErr
	}
	msgs, err := h.execute(h.run.Context(), h.run.Snapshot().Pending)
	if h.run.Context().Err() != nil {
		s, applyErr := h.gate.Apply(runstate.Event{Kind: runstate.Cancel})
		return Week04Report{Pause: ps, State: s, Payload: payload}, applyErr
	}
	if err != nil {
		return Week04Report{Pause: ps, State: next, Payload: payload, ExecutionErr: err}, err
	}
	next, err = h.gate.Apply(runstate.Event{Kind: runstate.ToolsReturned, Results: msgs})
	if err != nil && h.run.Context().Err() != nil {
		s, err := h.gate.ReconcileToolResults(queryCtx, source)
		return Week04Report{Pause: ps, State: s, Payload: payload}, err
	}
	return Week04Report{Pause: ps, State: next, Payload: payload, Reconciled: true}, err
}
