package main

import (
	"context"
	"fmt"
	"io"
	"os"
	"os/signal"

	"github.com/linko-zhao/mini-agent-runtime/internal/document"
	"github.com/linko-zhao/mini-agent-runtime/internal/model"
	"github.com/linko-zhao/mini-agent-runtime/internal/runtime"
)

func main() {
	ctx, stop := signal.NotifyContext(context.Background(), os.Interrupt)
	code := run(ctx, os.Args[1:], os.Stdout, os.Stderr)
	stop()
	os.Exit(code)
}

func run(ctx context.Context, args []string, stdout, stderr io.Writer) int {
	if len(args) != 1 {
		fmt.Fprintln(stderr, "usage: runtime '<question>'")
		return 2
	}
	script := model.Scripted{ToolName: document.ToolName, DocumentID: document.SecurityID}
	driver := runtime.New(script, document.Read, runtime.DefaultLimits())
	result, err := driver.Run(ctx, args[0])
	if err != nil {
		fmt.Fprintln(stderr, err)
		return 1
	}
	if _, err := fmt.Fprintln(stdout, result.Final); err != nil {
		fmt.Fprintln(stderr, err)
		return 1
	}
	return 0
}
