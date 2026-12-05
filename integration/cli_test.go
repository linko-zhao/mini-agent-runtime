package integration

import (
	"context"
	"errors"
	"os"
	"os/exec"
	"path/filepath"
	stdruntime "runtime"
	"strings"
	"testing"

	"github.com/linko-zhao/mini-agent-runtime/internal/document"
)

func TestR0X07_CLI(t *testing.T) {
	name := "runtime"
	if stdruntime.GOOS == "windows" {
		name += ".exe"
	}
	binary := filepath.Join(t.TempDir(), name)
	build := exec.CommandContext(t.Context(), "go", "build", "-o", binary, "./cmd/runtime")
	build.Dir = ".."
	build.Env = append(os.Environ(), "GOPROXY=off", "GOTOOLCHAIN=local", "CGO_ENABLED=0")
	if output, err := build.CombinedOutput(); err != nil {
		t.Fatalf("build: %v\n%s", err, output)
	}

	run := func(ctx context.Context, args ...string) (string, string, int) {
		t.Helper()
		cmd := exec.CommandContext(ctx, binary, args...)
		cmd.Env = []string{"HTTPS_PROXY=http://127.0.0.1:1", "HTTP_PROXY=http://127.0.0.1:1"}
		var stdout, stderr strings.Builder
		cmd.Stdout, cmd.Stderr = &stdout, &stderr
		exit := 0
		if err := cmd.Run(); err != nil {
			var exitErr *exec.ExitError
			if !errors.As(err, &exitErr) {
				t.Fatalf("launch: %v", err)
			}
			exit = exitErr.ExitCode()
		}
		return stdout.String(), stderr.String(), exit
	}

	stdout, stderr, exit := run(t.Context(), question)
	if stdout != "安全规范要求："+document.SecurityText+"\n" || stderr != "" || exit != 0 {
		t.Fatalf("success: stdout=%q stderr=%q exit=%d", stdout, stderr, exit)
	}
	stdout, stderr, exit = run(t.Context(), "")
	if stdout != "" || !strings.HasPrefix(stderr, "invalid_input:") || exit != 1 {
		t.Fatalf("invalid input: stdout=%q stderr=%q exit=%d", stdout, stderr, exit)
	}
	stdout, stderr, exit = run(t.Context())
	if stdout != "" || !strings.HasPrefix(stderr, "usage:") || exit != 2 {
		t.Fatalf("usage: stdout=%q stderr=%q exit=%d", stdout, stderr, exit)
	}
}
