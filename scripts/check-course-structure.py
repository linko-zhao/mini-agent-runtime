#!/usr/bin/env python3
"""Check course inventory, local resources, and implementation-evidence placement."""

import argparse
import json
import re
import subprocess
from dataclasses import dataclass, field
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit


LESSON = re.compile(r"l[0-9]{2,}/index\.html")
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
        "meta", "param", "source", "track", "wbr"}


@dataclass(eq=False)
class Element:
    tag: str
    attrs: dict = field(default_factory=dict)
    line: int = 0
    parent: "Element | None" = None
    children: list = field(default_factory=list)
    text: str = ""

    def has_class(self, name):
        return name in (self.attrs.get("class") or "").split()

    def ancestors(self):
        node = self.parent
        while node is not None:
            yield node
            node = node.parent

    def descendants(self):
        for child in self.children:
            yield child
            yield from child.descendants()

    def content(self):
        return self.text + "".join(child.content() for child in self.children)


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.current = Element("document")
        self.elements = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        node = Element(tag, dict(attrs), self.getpos()[0], self.current)
        self.current.children.append(node)
        self.elements.append(node)
        if tag not in VOID:
            self.current = node

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        node = self.current
        while node.parent is not None:
            if node.tag == tag:
                self.current = node.parent
                return
            node = node.parent

    def handle_data(self, data):
        self.current.text += data


def is_source_details(node):
    return node.tag == "details" and (
        node.has_class("source-evidence") or node.has_class("source-block")
    )


def has_local_explanation(details):
    siblings = details.parent.children
    position = siblings.index(details)
    earlier = siblings[:position]
    previous = next((node for node in reversed(earlier) if not is_source_details(node)), None)
    topical_heading = next((node for node in reversed(earlier) if node.tag in {"h2", "h3", "h4"}), None)
    return (
        previous is not None
        and previous.tag in {"p", "figure", "ol", "ul"}
        and "hidden" not in previous.attrs
        and not previous.has_class("caption")
        and bool(previous.content().strip())
        and (
            (topical_heading is not None and topical_heading.tag in {"h3", "h4"})
            or details.parent.has_class("source-context")
        )
    )


def check_resources(page, path):
    errors = []
    for node in page.elements:
        for attribute in ("href", "src"):
            reference = node.attrs.get(attribute)
            if not reference:
                continue
            parts = urlsplit(reference)
            if not parts.path or parts.scheme == "data":
                continue
            if parts.scheme or parts.netloc:
                if node.tag in {"script", "link", "img", "source"}:
                    errors.append(f"{path}:{node.line}: page resources must be local: {reference}")
                continue
            resource = path.parent / unquote(parts.path)
            if not resource.is_file():
                errors.append(f"{path}:{node.line}: missing local resource: {reference}")
    return errors


@lru_cache(maxsize=None)
def require_fixed_commit(repo_root, sha):
    result = subprocess.run(
        ["git", "cat-file", "-t", sha], cwd=repo_root, text=True, capture_output=True
    )
    if result.returncode or result.stdout.strip() != "commit":
        raise ValueError(f"fixed source link needs a commit SHA: {sha}")


@lru_cache(maxsize=None)
def require_fixed_source(repo_root, sha, path):
    require_fixed_commit(repo_root, sha)
    result = subprocess.run(
        ["git", "cat-file", "-t", f"{sha}:{path}"],
        cwd=repo_root, text=True, capture_output=True,
    )
    if result.returncode or result.stdout.strip() != "blob":
        raise ValueError(f"fixed source file does not exist: {sha}:{path}")


@lru_cache(maxsize=None)
def fixed_source_lines(repo_root, sha, path, start, end):
    require_fixed_source(repo_root, sha, path)
    result = subprocess.run(
        ["git", "show", f"{sha}:{path}"], cwd=repo_root, text=True, capture_output=True
    )
    if result.returncode:
        raise ValueError(result.stderr.strip())
    lines = result.stdout.splitlines()
    start, end = int(start), int(end)
    if start < 1 or end < start:
        raise ValueError("invalid source line range")
    if end > len(lines):
        raise ValueError("source line range exceeds fixed file")
    return lines[start - 1:end]


def excerpt_matches(excerpt, source_lines):
    lines = excerpt.splitlines()
    if not any(line.strip() == "…" for line in lines):
        return lines == source_lines
    segments = [[]]
    for line in lines:
        if line.strip() == "…":
            segments.append([])
        else:
            segments[-1].append(line)
    position = 0
    for segment in segments:
        for start in range(position, len(source_lines) - len(segment) + 1):
            if source_lines[start:start + len(segment)] == segment:
                position = start + len(segment)
                break
        else:
            return False
    return True


def check_lesson(path, source_sha, is_l01_reference, repo_root):
    errors = []
    source_groups = set()
    page = Page(path)
    errors.extend(check_resources(page, path))
    for block in (node for node in page.elements if node.tag == "pre"):
        ancestors = list(block.ancestors())
        label = block.attrs.get("aria-label") or ""
        kind = block.attrs.get("data-code-kind")
        source = next((node for node in ancestors if "data-path" in node.attrs), None)
        if source is not None:
            kind = "source"
        elif is_l01_reference and kind is None:
            # Published L01 predates explicit purpose attributes.
            if block.attrs.get("aria-labelledby") == "payload-title":
                kind = "run-data"
            elif label == "教学伪代码":
                kind = "pseudocode"
            elif label in {"基线和验证命令", "修改 fixture 后的验证命令", "预算验证命令"}:
                kind = "command"

        def report(message):
            errors.append(f"{path}:{block.line}: {message}")

        if kind in {"command", "run-data", "signature"}:
            continue
        if kind not in {"source", "pseudocode"}:
            report("preformatted block has no recognized purpose")
            continue
        metadata_complete = source is not None and all(
            source.attrs.get(key) for key in ("data-path", "data-start", "data-end")
        )
        if kind == "source" and not metadata_complete:
            report("source excerpt needs path and line metadata")
        if kind == "source" and metadata_complete:
            source_path = source.attrs["data-path"]
            start, end = source.attrs["data-start"], source.attrs["data-end"]
            expected_range = f"L{start}-L{end}"
            accepted_ranges = {expected_range, f"L{start}"} if start == end else {expected_range}
            matching = None
            for node in source.descendants():
                if node.tag != "a":
                    continue
                parts = urlsplit(node.attrs.get("href", ""))
                reference = REPO_SOURCE.fullmatch(parts.path)
                if (parts.scheme == "https" and parts.netloc == "github.com"
                        and reference and re.fullmatch(r"[0-9a-f]{40}", reference[1])
                        and unquote(reference[2]) == source_path and parts.fragment in accepted_ranges):
                    matching = reference
                    break
            if matching is None or (source_sha is not None and matching.group(1) != source_sha):
                report("source excerpt needs a fixed source link matching its metadata and manifest sourceSha")
            else:
                sha = source_sha or matching.group(1)
                try:
                    lines = fixed_source_lines(repo_root, sha, source_path, start, end)
                except ValueError as error:
                    report(f"fixed source is unavailable: {error}")
                else:
                    if not excerpt_matches(block.content(), lines):
                        report("source excerpt does not match fixed source")
        if kind == "pseudocode" and not label:
            report("pseudocode needs an accessible label")
        group = next((node for node in ancestors if is_source_details(node)), None)
        if group is None:
            report("implementation evidence must be inside a source details element")
            continue
        source_groups.add(group)
        if any("open" in node.attrs for node in ancestors if node.tag == "details"):
            report("implementation evidence defaults open")
        if not has_local_explanation(group):
            report("implementation evidence must follow its explanation locally")
    if not source_groups:
        errors.append(f"{path}: no local implementation evidence found")
    return errors


def check(root, repo_root):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    entries = manifest["units"]
    records = {entry["path"]: entry.get("sourceSha") for entry in entries}
    actual = {path.relative_to(root).as_posix() for path in root.glob("l*/index.html")
              if LESSON.fullmatch(path.relative_to(root).as_posix())}
    index_path = root / "index.html"
    index = Page(index_path)
    errors = check_resources(index, index_path)
    listed = []
    for link in (node for node in index.elements if node.tag == "a" and node.attrs.get("href")):
        parts = urlsplit(link.attrs["href"])
        path = parts.path.removeprefix("./")
        if not parts.scheme and not parts.netloc and LESSON.fullmatch(path):
            listed.append(path)
    if len(records) != len(entries) or len(listed) != len(set(listed)):
        errors.append("duplicate course paths in manifest or entrance")
    if set(records) != actual:
        errors.append(f"manifest and lesson directories differ: {sorted(set(records) ^ actual)}")
    if set(listed) != actual:
        errors.append(f"entrance and lesson directories differ: {sorted(set(listed) ^ actual)}")
    for path in sorted(actual):
        errors.extend(check_lesson(root / path, records.get(path), path == "l01/index.html", repo_root))
    return actual, errors


FENCE = re.compile(r" {0,3}(`{3,}|~{3,})")
HEADING = re.compile(r" {0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
HTML_ANCHOR = re.compile(r"<[^>]+\b(?:id|name)=[\"']([^\"']+)")
REPO_SOURCE = re.compile(r"/linko-zhao/mini-agent-runtime/blob/([^/]+)/(.+)")


def markdown_links(text):
    """Yield inline link destinations outside code, with one-based line numbers."""
    position, line, fence = 0, 1, None

    def advance(end):
        nonlocal position, line
        line += text.count("\n", position, end)
        position = end

    while position < len(text):
        if position == 0 or text[position - 1] == "\n":
            marker = FENCE.match(text, position)
            if marker:
                mark = marker.group(1)
                if fence is None:
                    fence = (mark[0], len(mark))
                elif mark[0] == fence[0] and len(mark) >= fence[1]:
                    fence = None
                end = text.find("\n", position)
                advance(len(text) if end < 0 else end + 1)
                continue
            if fence is not None:
                end = text.find("\n", position)
                advance(len(text) if end < 0 else end + 1)
                continue
        if text[position] == "\\":
            advance(min(position + 2, len(text)))
            continue
        if text[position] == "`":
            end = position
            while end < len(text) and text[end] == "`":
                end += 1
            marker = text[position:end]
            closing = text.find(marker, end)
            advance(len(text) if closing < 0 else closing + len(marker))
            continue

        start = position
        if text[position] == "[":
            cursor = position + 1
        elif text.startswith("![", position):
            cursor = position + 2
        else:
            advance(position + 1)
            continue
        depth = 1
        while cursor < len(text):
            char = text[cursor]
            if char == "\\":
                cursor += 2
                continue
            if char == "[":
                depth += 1
            elif char == "]":
                depth -= 1
                if depth == 0:
                    break
            cursor += 1
        if depth or cursor + 1 >= len(text) or text[cursor + 1] != "(":
            advance(start + 1)
            continue

        cursor += 2
        while cursor < len(text) and text[cursor].isspace():
            cursor += 1
        if cursor < len(text) and text[cursor] == "<":
            end = text.find(">", cursor + 1)
            if end < 0:
                advance(start + 1)
                continue
            reference = text[cursor + 1:end]
            cursor = end + 1
        else:
            begin, parentheses = cursor, 0
            while cursor < len(text):
                char = text[cursor]
                if char == "\\":
                    cursor += 2
                    continue
                if char == "(":
                    parentheses += 1
                elif char == ")":
                    if parentheses == 0:
                        break
                    parentheses -= 1
                elif char.isspace() and parentheses == 0:
                    break
                cursor += 1
            reference = text[begin:cursor]
        closing = text.find(")", cursor)
        if closing < 0:
            advance(start + 1)
            continue
        if reference:
            yield re.sub(r"\\([()<>\\])", r"\1", reference), line
        advance(closing + 1)


def markdown_anchor(title):
    return re.sub(r"[^\w\- ]", "", title).strip().lower().replace(" ", "-")


def markdown_anchors(text):
    anchors = set(HTML_ANCHOR.findall(text))
    counts, fence = {}, None
    for line in text.splitlines():
        marker = FENCE.match(line)
        if marker:
            mark = marker.group(1)
            if fence is None:
                fence = (mark[0], len(mark))
            elif mark[0] == fence[0] and len(mark) >= fence[1]:
                fence = None
            continue
        if fence is not None:
            continue
        heading = HEADING.match(line)
        if heading is None:
            continue
        title = re.sub(r"[`*_~]", "", heading.group(2))
        slug = markdown_anchor(title)
        count = counts.get(slug, 0)
        counts[slug] = count + 1
        anchors.add(slug if count == 0 else f"{slug}-{count}")
    return anchors


def check_markdown(path, repo_root):
    errors = []
    text = path.read_text(encoding="utf-8")
    anchors = markdown_anchors(text)
    for reference, line in markdown_links(text):
        parts = urlsplit(reference)
        source = REPO_SOURCE.fullmatch(parts.path) if parts.netloc == "github.com" else None
        if source is not None:
            sha, source_path = source.groups()
            source_path = unquote(source_path)
            if re.fullmatch(r"[0-9a-f]{40}", sha) is None:
                errors.append(f"{path}:{line}: fixed source link needs a full SHA: {reference}")
                continue
            try:
                require_fixed_source(repo_root, sha, source_path)
                anchor = re.fullmatch(r"L([0-9]+)(?:-L([0-9]+))?", parts.fragment)
                if anchor is not None:
                    start = anchor.group(1)
                    fixed_source_lines(repo_root, sha, source_path, start, anchor.group(2) or start)
                elif Path(source_path).suffix in {".go", ".py"}:
                    errors.append(f"{path}:{line}: source link needs a line anchor: {reference}")
            except ValueError as error:
                errors.append(f"{path}:{line}: fixed source is unavailable: {error}")
            continue
        if not parts.path:
            anchor = unquote(parts.fragment)
            if anchor and not parts.scheme and not parts.netloc and anchor not in anchors:
                errors.append(f"{path}:{line}: missing local anchor: {reference}")
            continue
        if parts.scheme or parts.netloc:
            continue
        resource = path.parent / unquote(parts.path)
        if not resource.is_file():
            errors.append(f"{path}:{line}: missing local resource: {reference}")
    return errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("course_root", nargs="?", type=Path, default=Path("docs/course-v2"))
    parser.add_argument("--markdown", nargs="+", type=Path, metavar="PATH",
                        help="check local links and fixed source references in Markdown drafts")
    parser.add_argument("--render-markdown", type=Path, metavar="CONTENT",
                        help="check a candidate using the same AST and bindings as the LDS builder")
    args = parser.parse_args(argv)
    repo_root = Path(__file__).resolve().parents[1]
    try:
        if args.render_markdown:
            import os
            import sys

            from course_render.lesson import Lesson

            os.environ["GIT_NO_LAZY_FETCH"] = "1"
            Lesson(args.render_markdown.resolve(strict=True), repo_root, sys.modules[__name__]).render()
            print(f"Markdown rendering contract passed: {args.render_markdown}")
            return
        if args.markdown:
            problems = [problem for path in args.markdown
                        for problem in check_markdown(path, repo_root)]
            if problems:
                parser.exit(1, "\n".join(problems) + "\n")
            print(f"Markdown checks passed: {len(args.markdown)} file(s)")
            return
        lessons, problems = check(args.course_root, repo_root)
    except (OSError, KeyError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")
    if problems:
        parser.exit(1, "\n".join(problems) + "\n")
    print("Course structure passed: " + (", ".join(sorted(lessons)) or "no published lessons"))


if __name__ == "__main__":
    main()
