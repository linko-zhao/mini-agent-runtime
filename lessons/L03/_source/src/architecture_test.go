package integration

import (
	"go/ast"
	"go/parser"
	"go/token"
	"io/fs"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
)

func TestR0ProductionArchitecture(t *testing.T) {
	const module = "github.com/linko-zhao/mini-agent-runtime/"
	fset := token.NewFileSet()
	var calls []string

	for _, root := range []string{"../cmd", "../internal"} {
		err := filepath.WalkDir(root, func(path string, entry fs.DirEntry, err error) error {
			if err != nil {
				return err
			}
			if entry.IsDir() || !strings.HasSuffix(path, ".go") || strings.HasSuffix(path, "_test.go") {
				return nil
			}
			file, err := parser.ParseFile(fset, path, nil, 0)
			if err != nil {
				return err
			}
			for _, imp := range file.Imports {
				importPath, err := strconv.Unquote(imp.Path.Value)
				if err != nil {
					return err
				}
				switch file.Name.Name {
				case "model", "document":
					if strings.HasPrefix(importPath, module) {
						t.Errorf("%s imports %s", path, importPath)
					}
				case "runtime":
					if strings.HasPrefix(importPath, module) &&
						importPath != module+"internal/model" && importPath != module+"internal/document" {
						t.Errorf("%s imports %s", path, importPath)
					}
				}
			}
			ast.Inspect(file, func(node ast.Node) bool {
				if call, ok := node.(*ast.CallExpr); ok {
					if method, ok := call.Fun.(*ast.SelectorExpr); ok && method.Sel.Name == "Generate" {
						calls = append(calls, fset.Position(call.Pos()).Filename)
					}
				}
				return true
			})
			return nil
		})
		if err != nil {
			t.Fatal(err)
		}
	}
	if len(calls) != 1 || calls[0] != filepath.FromSlash("../internal/runtime/driver.go") {
		t.Fatalf("expected one production Generate call in Driver, got %v", calls)
	}
}
