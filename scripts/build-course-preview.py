#!/usr/bin/env python3
"""Build a standalone LDS preview from a course candidate's Markdown."""

import argparse
import importlib.metadata
import os
import re
import subprocess
import sys
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import BadZipFile, ZipFile

from course_render.resources import load_json


SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
VENDOR = SCRIPTS / "course_render/vendor"
STYLES = (
    "styles/tokens.css", "styles/foundations.css", "styles/layout.css", "styles/controls.css",
    "styles/components.css", "diagrams/figure.css", "learning/learning.css", "workbench/workbench.css",
)


def vendor_archive():
    lock = VENDOR / "vendor-lock.json"
    data = load_json(lock)
    if not isinstance(data, dict) or data.keys() != {"version", "releaseUrl", "sha256"}:
        raise ValueError(f"{lock}: invalid LDS vendor lock fields")
    version = data["version"]
    if not isinstance(version, str) or not re.fullmatch(r"\d+\.\d+\.\d+(?:-[\w.-]+)?", version):
        raise ValueError(f"{lock}: invalid LDS release version")
    archive = VENDOR / f"learning-design-system-{version}.zip"
    verified = subprocess.run(["node", str(VENDOR / "verify-vendor.mjs"), str(lock), str(archive)],
                              capture_output=True, text=True)
    if verified.returncode:
        raise ValueError(f"{lock}: LDS vendor verification failed\n{verified.stderr.strip()}")
    return archive


def structure_checker():
    spec = spec_from_file_location("course_structure", SCRIPTS / "check-course-structure.py")
    checker = module_from_spec(spec)
    sys.modules[spec.name] = checker
    spec.loader.exec_module(checker)
    return checker


def candidate_path(path):
    source = path.resolve(strict=True)
    if source.name != "content.md" or path.is_symlink() or not source.is_file():
        raise ValueError(f"{path}: expected a regular candidate content.md")
    if path.absolute().is_relative_to(ROOT) or source.is_relative_to(ROOT):
        directory = source.parent
        if directory.parent != ROOT / "docs/course-v2" or not directory.name.endswith("-candidate"):
            raise ValueError(f"{source}: expected docs/course-v2/<name>-candidate/content.md")
    return source


def preview_path(path, source):
    directory = path.parent.resolve(strict=True)
    output = directory / path.name
    if (output.suffix != ".html" or output.is_symlink() or output.is_relative_to(ROOT)
            or output.is_relative_to(source.parent)):
        raise ValueError(f"{path}: preview HTML must be outside the checkout and candidate")
    # Also protect other worktrees, including the learner's own worktree.
    result = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"], cwd=directory,
                            capture_output=True, text=True)
    if result.stdout.strip() == "true":
        raise ValueError(f"{path}: preview destination is inside a Git worktree")
    return output


def page(lesson, archive):
    from html import escape

    toc, body = lesson.render()
    tools = f'<a class="lds-header-lab" href="#{lesson.lab}">去实验 ↓</a>' if lesson.lab else ""
    if lesson.options:
        tools += ('<select class="lds-compact-nav" aria-label="章节定位" disabled><option value="">目录</option>'
                  + "".join(lesson.options) + "</select>")
    title = escape(lesson.headings[0].title)
    try:
        with ZipFile(archive) as assets:
            css = "\n".join(assets.read(name).decode("utf-8") for name in STYLES)
            script = (SCRIPTS / "course_render/fragments.js").read_text(encoding="utf-8")
            for name in ("runtime/page-shell.js", "runtime/figure.js"):
                script += "\n" + assets.read(name).decode("utf-8")
            if lesson.has_workbench:
                script += "\n" + assets.read("workbench/workbench.js").decode("utf-8")
                script += "\n" + (SCRIPTS / "course_render/scenario.js").read_text(encoding="utf-8")
    except (BadZipFile, KeyError) as error:
        raise ValueError(f"{archive}: invalid LDS release assets: {error}") from error
    return f'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; img-src data:; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; form-action 'none'">
<title>{title}</title>
<style>{css}
/* Keep focus until the LDS media query listener transfers it. */
:root[data-lds-compact-nav] .lds-toc:focus-within,
:root[data-lds-compact-nav] .lds-compact-nav:focus {{ display: block; }}
.lds-brand {{ flex: 1 1 6rem; min-inline-size: 0; }}
.mar-lesson-title {{
  min-inline-size: 0;
  overflow-wrap: anywhere;
  text-wrap: pretty;
  display: -webkit-box;
  -webkit-box-orient: vertical;
  -webkit-line-clamp: 2;
  overflow: hidden;
}}
.lds-page-content img:not(.lds-figure img) {{ max-inline-size: 100%; height: auto; }}
[data-mar-scenario] [hidden] {{ display: none !important; }}
[data-workbench-predictions] fieldset {{
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  min-inline-size: 0;
  padding: 0;
  border: 0;
  margin: 0 0 var(--space-3);
  overflow-wrap: anywhere;
}}
[data-workbench-predictions] legend {{ padding: 0; max-inline-size: 100%; font-weight: var(--font-weight-medium); }}
[data-mar-scenario] [data-code-kind="run-data"] {{ white-space: break-spaces; overflow-wrap: anywhere; }}
[data-workbench-canvas] {{ flex-wrap: wrap; }}
[data-workbench-canvas] .lds-workbench-node {{ flex-basis: 2rem; }}
[data-mar-scenario] {{ scroll-margin-block-start: calc(var(--lds-header-height) + var(--space-4)); }}
[data-mar-scenario] .lds-workbench-line {{ display: grid; grid-template-columns: 10rem minmax(0,1fr); }}
[data-mar-scenario] [data-workbench-status] {{ min-block-size: 2lh; max-inline-size: 100%; }}
[data-mar-scenario] .mar-stack {{ display: grid; grid-template-columns: minmax(0,1fr); }}
.mar-stack > * {{ grid-area: 1 / 1; }}
.mar-stack > [aria-hidden] {{ visibility: hidden; }}
@media (max-width: 32rem) {{
  [data-mar-scenario] .lds-workbench-line {{ grid-template-columns: minmax(0,1fr); }}
}}
[data-mar-scenario] .mar-input {{ grid-column: auto; }}
@media (max-width: 36rem) {{
  [data-mar-scenario] > :is(.mar-input, form) {{ grid-column: 1 / -1; }}
  .lds-figure-header:has(.lds-figure-open) {{ flex-wrap: wrap; }}
  .lds-figure-header:has(.lds-figure-open) .mar-zoom-hint {{
    display: block; flex-basis: 100%; color: var(--text-secondary); font-size: 1rem;
  }}
}}
.mar-zoom-hint {{ display: none; }}
</style>
</head>
<body>
<a class="lds-skip-link" href="#{lesson.main_id}">跳到正文</a>
<header class="lds-page-header">
  <div class="lds-header-inner">
    <div class="lds-brand"><strong class="mar-course-name" title="Mini Agent Runtime">MAR</strong>
    <span class="mar-lesson-title">{title}</span></div>
    <div class="lds-header-tools">{tools}</div>
  </div>
</header>
<div class="lds-page-shell">
<details class="lds-toc"><summary>目录</summary><nav aria-label="目录"><ul>{toc}</ul></nav></details>
<main class="lds-page-content" id="{lesson.main_id}" tabindex="-1">
{body}
</main>
</div>
<script>{script}</script>
</body>
</html>
'''


def write_preview(output, html, lesson, checker):
    temporary = None
    try:
        with NamedTemporaryFile(dir=output.parent, suffix=".html", delete=False,
                                mode="w", encoding="utf-8", newline="\n") as stream:
            temporary = Path(stream.name)
            stream.write(html)
        if lesson.has_code_evidence:
            errors = checker.check_lesson(temporary, lesson.source_sha, False, ROOT)
        else:
            errors = checker.check_resources(checker.Page(temporary), temporary)
        if errors:
            raise ValueError("\n".join(errors).replace(str(temporary), str(lesson.source)))
        temporary.replace(output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        os.environ["GIT_NO_LAZY_FETCH"] = "1"
        source = candidate_path(args.source)
        output = preview_path(args.output, source)
        archive = vendor_archive()
        for name, expected in (("markdown-it-py", "4.0.0"), ("mdurl", "0.1.2"), ("pillow", "12.3.0")):
            if importlib.metadata.version(name) != expected:
                raise ValueError(f"expected {name}=={expected}; install scripts/course_render/requirements.txt")
        from course_render.lesson import Lesson

        checker = structure_checker()
        lesson = Lesson(source, ROOT, checker)
        write_preview(output, page(lesson, archive), lesson, checker)
    except importlib.metadata.PackageNotFoundError as error:
        parser.exit(1, f"error: missing {error.name}; install scripts/course_render/requirements.txt\n")
    except (OSError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")
    print(f"Preview built: {output}")


if __name__ == "__main__":
    main()
