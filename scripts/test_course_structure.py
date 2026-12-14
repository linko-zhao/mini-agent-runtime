import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / "docs/course-v2"
ARCHIVED_COURSE = ROOT / "docs/course-archive/main-2026-12-14/course-v2"
CHECKER = ROOT / "scripts/check-course-structure.py"


class CourseStructureCliTest(unittest.TestCase):
    def run_checker(self, course=COURSE):
        return subprocess.run(
            ["python3", str(CHECKER), str(course)],
            cwd=ROOT,
            text=True,
            capture_output=True,
        )

    def run_markdown(self, *paths):
        return subprocess.run(
            ["python3", str(CHECKER), "--markdown", *(str(path) for path in paths)],
            cwd=ROOT, text=True, capture_output=True,
        )

    def assert_rejected(self, course, message):
        result = self.run_checker(course)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(message, result.stderr)

    def edit_lesson(self, course, old, new):
        path = course / "l01/index.html"
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1))

    def test_markdown_checks_local_attachments_and_fixed_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            draft = root / "content.md"
            draft.write_text(
                "# 示例\n\n"
                "[固定源码](https://github.com/linko-zhao/mini-agent-runtime/blob/"
                "78be98ad43752c007767bf1e66d4d8bd3e09ab59/"
                "internal/runtime/protocol.go#L1-L20)\n"
                "[单行源码](https://github.com/linko-zhao/mini-agent-runtime/blob/"
                "78be98ad43752c007767bf1e66d4d8bd3e09ab59/"
                "internal/runtime/protocol.go#L14)\n"
                "[固定验收](https://github.com/linko-zhao/mini-agent-runtime/blob/"
                "78be98ad43752c007767bf1e66d4d8bd3e09ab59/"
                "docs/architecture/stages/R0-Acceptance.md#行为证据)\n"
                "[Fixture (v2) [JSON]](trace(v2).txt)\n"
                "[来源附件](attachment.txt)\n"
                "[参考答案](#参考答案)\n"
                "```md\n[代码示例](missing.txt)\n```\n"
                "## 参考答案\n",
                encoding="utf-8",
            )
            (root / "attachment.txt").write_text("fixed evidence\n", encoding="utf-8")
            (root / "trace(v2).txt").write_text("nested fixture\n", encoding="utf-8")
            result = self.run_markdown(draft)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("Markdown checks passed", result.stdout)

    def test_markdown_rejects_missing_or_unfixed_evidence(self):
        sha = "78be98ad43752c007767bf1e66d4d8bd3e09ab59"
        tree = "83ab65fa79c0872ec3b0bb4424cdb7c87af354f4"
        source_url = "https://github.com/linko-zhao/mini-agent-runtime/blob"
        cases = [
            ("[附件](missing.txt)\n", "missing local resource"),
            ("[Fixture (v2) [JSON]](missing.json)\n", "missing local resource"),
            ("[参考答案](#missing)\n", "missing local anchor"),
            (f"[源码]({source_url}/main/internal/runtime/protocol.go#L1-L20)\n",
             "fixed source link needs a full SHA"),
            (f"[源码]({source_url}/{tree}/internal/runtime/protocol.go#L1-L20)\n",
             "fixed source link needs a commit SHA"),
            (f"[源码]({source_url}/{sha}/internal/runtime/protocol.go)\n",
             "source link needs a line anchor"),
            (f"[源码]({source_url}/{sha}/missing.go#L1)\n",
             "fixed source is unavailable"),
            (f"[源码]({source_url}/{sha}/internal/runtime/protocol.go#L1-L999)\n",
             "source line range exceeds fixed file"),
        ]
        for text, message in cases:
            with self.subTest(message=message), tempfile.TemporaryDirectory() as directory:
                draft = Path(directory) / "content.md"
                draft.write_text(text, encoding="utf-8")
                result = self.run_markdown(draft)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(message, result.stderr)

    def test_empty_course_has_zero_published_units(self):
        with tempfile.TemporaryDirectory() as directory:
            course = Path(directory) / "course"
            course.mkdir()
            (course / "manifest.json").write_text(
                '{"schemaVersion": 1, "units": []}\n', encoding="utf-8",
            )
            (course / "index.html").write_text(
                "<!doctype html><html><body><p>新课程从 L01 开始，尚未发布。</p></body></html>\n",
                encoding="utf-8",
            )
            result = self.run_checker(course)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("no published lessons", result.stdout)

    def test_published_l01_and_short_signature_pass(self):
        result = self.run_checker(ARCHIVED_COURSE)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("l01/index.html", result.stdout)

        with tempfile.TemporaryDirectory() as directory:
            course = Path(directory) / "course"
            shutil.copytree(ARCHIVED_COURSE, course)
            self.edit_lesson(
                course,
                '<h3>Driver.Run 如何推进一次请求</h3>',
                '<h3>Driver.Run 如何推进一次请求</h3>\n'
                '<pre data-code-kind="signature" aria-label="Run 短签名">'
                '<code>Run(ctx, input) (Result, error)</code></pre>',
            )
            result = self.run_checker(course)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_rejects_open_detached_and_unclassified_implementation(self):
        cases = [
            (
                "open",
                '<details class="source-evidence">',
                '<details class="source-evidence" open>',
                "defaults open",
            ),
            (
                "detached",
                '<details class="source-evidence">',
                '<details class="source-evidence" data-test-detached>',
                "follow its explanation locally",
            ),
            (
                "unclassified",
                '<h3>Driver.Run 如何推进一次请求</h3>',
                '<h3>Driver.Run 如何推进一次请求</h3><pre><code>implementation()</code></pre>',
                "no recognized purpose",
            ),
        ]
        for name, old, new, message in cases:
            with self.subTest(name), tempfile.TemporaryDirectory() as directory:
                course = Path(directory) / "course"
                shutil.copytree(ARCHIVED_COURSE, course)
                if name == "detached":
                    path = course / "l01/index.html"
                    text = path.read_text()
                    marker = '<details class="source-evidence">'
                    start = text.index(marker)
                    end = text.index("</details>", start) + len("</details>")
                    block = text[start:end]
                    text = text[:start] + text[end:]
                    insertion = text.index('<h2 id="practice-heading">隔离实践</h2>')
                    insertion = text.index("</h2>", insertion) + len("</h2>")
                    text = text[:insertion] + block + text[insertion:]
                    path.write_text(text)
                else:
                    self.edit_lesson(course, old, new)
                self.assert_rejected(course, message)

    def test_rejects_visible_pseudocode(self):
        with tempfile.TemporaryDirectory() as directory:
            course = Path(directory) / "course"
            shutil.copytree(ARCHIVED_COURSE, course)
            path = course / "l01/index.html"
            text = path.read_text()
            start = text.index('<pre tabindex="0" aria-label="教学伪代码">')
            end = text.index("</pre>", start) + len("</pre>")
            block = text[start:end]
            text = text[:start] + text[end:]
            insertion = text.index('<h3>Driver.Run 如何推进一次请求</h3>')
            path.write_text(text[:insertion] + block + text[insertion:])
            self.assert_rejected(course, "inside a source details element")

    def test_rejects_unverifiable_source_evidence(self):
        sha = "78be98ad43752c007767bf1e66d4d8bd3e09ab59"
        cases = [
            (
                "metadata",
                'data-start="22"',
                'data-start=""',
                "path and line metadata",
            ),
            (
                "altered excerpt",
                "func run(ctx context.Context, args []string, stdout, stderr io.Writer) int {",
                "func altered(ctx context.Context, args []string, stdout, stderr io.Writer) int {",
                "does not match fixed source",
            ),
            (
                "floating sha",
                f"/blob/{sha}/cmd/runtime/main.go",
                "/blob/main/cmd/runtime/main.go",
                "fixed source link",
            ),
            (
                "path mismatch",
                f"/blob/{sha}/cmd/runtime/main.go",
                f"/blob/{sha}/internal/runtime/driver.go",
                "fixed source link",
            ),
        ]
        for name, old, new, message in cases:
            with self.subTest(name), tempfile.TemporaryDirectory() as directory:
                course = Path(directory) / "course"
                shutil.copytree(ARCHIVED_COURSE, course)
                self.edit_lesson(course, old, new)
                self.assert_rejected(course, message)

    def test_rejects_source_range_beyond_eof(self):
        with tempfile.TemporaryDirectory() as directory:
            course = Path(directory) / "course"
            shutil.copytree(ARCHIVED_COURSE, course)
            path = course / "l01/index.html"
            text = path.read_text()
            text = text.replace('data-end="24"', 'data-end="999"', 1)
            text = text.replace("document.go#L16-L24", "document.go#L16-L999", 1)
            path.write_text(text)
            self.assert_rejected(course, "source line range exceeds fixed file")

    def test_rejects_missing_or_remote_page_resources(self):
        cases = [
            (
                "missing",
                'href="r0-source-excerpts.txt"',
                'href="missing.txt"',
                "missing local resource",
            ),
            (
                "remote script",
                '<script defer src="lesson.js"></script>',
                '<script defer src="https://example.com/lesson.js"></script>',
                "page resources must be local",
            ),
        ]
        for name, old, new, message in cases:
            with self.subTest(name), tempfile.TemporaryDirectory() as directory:
                course = Path(directory) / "course"
                shutil.copytree(ARCHIVED_COURSE, course)
                self.edit_lesson(course, old, new)
                self.assert_rejected(course, message)

    def test_rejects_manifest_and_navigation_drift(self):
        cases = ["navigation", "unlisted lesson", "duplicate navigation"]
        for name in cases:
            with self.subTest(name), tempfile.TemporaryDirectory() as directory:
                course = Path(directory) / "course"
                shutil.copytree(ARCHIVED_COURSE, course)
                index = course / "index.html"
                text = index.read_text()
                link = '<a href="l01/index.html">'
                if name == "navigation":
                    index.write_text(text.replace(link, '<a href="#l01">', 1))
                    message = "entrance and lesson directories differ"
                elif name == "duplicate navigation":
                    index.write_text(text.replace(link, link + link, 1))
                    message = "duplicate course paths"
                else:
                    target = course / "l02"
                    target.mkdir()
                    shutil.copy2(course / "l01/index.html", target / "index.html")
                    message = "entrance and lesson directories differ"
                self.assert_rejected(course, message)


if __name__ == "__main__":
    unittest.main()
