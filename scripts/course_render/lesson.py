"""CommonMark/GFM rendering and the five explicit presentation bindings."""

import re
from dataclasses import dataclass
from html import escape
from urllib.parse import quote

from markdown_it import MarkdownIt
from markdown_it.token import Token

from . import mar
from .resources import Target, embed, load_json, local_file, resolve_target


ROLES = {"command": "实践命令", "signature": "短签名", "run-data": "实验数据", "pseudocode": "教学伪代码"}
SECTION_KINDS = {"handout", "answers"}
RESOURCE_KINDS = {"source", "wide-figure", "workbench"}


@dataclass
class Heading:
    index: int
    level: int
    title: str
    anchor: str


@dataclass
class Reference:
    token: Token
    target: Target
    index: int
    standalone: bool


class Lesson:
    def __init__(self, source, repo_root, checker):
        self.source = source
        self.checker = checker
        self.repo_root = repo_root
        self.md = MarkdownIt("commonmark").enable("table")
        # Inspect every parsed URI ourselves rather than rendering rejected links as plain text.
        self.md.validateLink = lambda _: True
        self.md.normalizeLink = lambda url: url
        text = source.read_text(encoding="utf-8")
        self.tokens = self.md.parse(text)
        lines = text.split("\n")
        metadata = (lines[token.map[0]] for index, token in enumerate(self.tokens)
                    if token.type == "inline" and token.level == 3 and token.map
                    and self.tokens[index - 2].type == "list_item_open")
        try:
            self.source_sha = mar.source_sha(metadata)
            if self.source_sha:
                checker.require_fixed_commit(repo_root, self.source_sha)
        except ValueError as error:
            self.fail("sourceSha", error)
        self.headings = self.find_headings()
        self.ids = {heading.anchor for heading in self.headings}
        self.main_id = self.unique_id("content")
        self.references = self.find_references()
        self.sections, self.bound = self.read_bindings()
        self.has_workbench = any(binding["kind"] == "workbench" for binding in self.bound.values())
        self.has_code_evidence = False

    def unique_id(self, name):
        while name in self.ids:
            name += "-"
        self.ids.add(name)
        return name

    def fail(self, where, reason):
        raise ValueError(f"{self.source}:{where}: {reason}")

    def line(self, index):
        for cursor in range(index, -1, -1):
            if self.tokens[cursor].map is not None:
                return self.tokens[cursor].map[0] + 1
        return 1

    def find_headings(self):
        headings, counts, ids = [], {}, set()
        for index, token in enumerate(self.tokens):
            if token.type != "heading_open":
                continue
            level = int(token.tag[1:])
            children = self.tokens[index + 1].children or []
            if (token.level or level > 4 or (not headings and level != 1)
                    or (headings and (level == 1 or level > headings[-1].level + 1))):
                self.fail(self.line(index), "expected one H1 and an H2–H4 outline without skipped levels")
            if any(child.type not in {"text", "em_open", "em_close", "strong_open", "strong_close",
                                      "code_inline", "softbreak"} for child in children):
                self.fail(self.line(index), "headings allow only text, emphasis and inline code")
            title = plain(children)
            stem = self.checker.markdown_anchor(title)
            count = counts.get(stem, 0)
            anchor = f"{stem}-{count}" if count else stem
            if not stem or anchor in ids:
                self.fail(self.line(index), f"empty or colliding heading anchor: {anchor!r}")
            counts[stem] = count + 1
            ids.add(anchor)
            token.attrSet("id", anchor)
            token.attrSet("tabindex", "-1")
            headings.append(Heading(index, level, title, anchor))
        if not headings:
            self.fail(1, "missing H1")
        return headings

    def find_references(self):
        anchors = {heading.anchor for heading in self.headings}
        result = []
        for index, token in enumerate(self.tokens):
            if token.type == "html_block":
                self.fail(self.line(index), "embedded HTML is not allowed")
            if token.type != "inline":
                continue
            children = token.children or []
            standalone = self.tokens[index - 1].type == "paragraph_open" and token.level == 1
            for child in walk(children):
                if child.type == "html_inline":
                    self.fail(self.line(index), "embedded HTML is not allowed")
                if child.type not in {"image", "link_open"}:
                    continue
                image = child.type == "image"
                url = child.attrGet("src" if image else "href")
                try:
                    target = resolve_target(self.source.parent, url)
                    if image and not target.file:
                        raise ValueError("images must be candidate-local")
                    if not target.file:
                        if url.startswith("#") and target.fragment not in anchors:
                            raise ValueError(f"missing local anchor: {target.fragment}")
                        if not url.startswith("#"):
                            mar.validate_source_link(self.checker, self.repo_root, url)
                except (ValueError, OSError) as error:
                    self.fail(self.line(index), f"{url}: {error}")
                only_link = (not image and child is children[0] and children[-1].type == "link_close"
                             and sum(item.type == "link_open" for item in children) == 1
                             and not any(item.type == "image" for item in children))
                only_image = image and len(children) == 1 and child is children[0]
                result.append(Reference(child, target, index, standalone and (only_image or only_link)))
        return result

    def read_bindings(self):
        path = self.source.with_name("render.json")
        if not path.exists() and not path.is_symlink():
            return {}, {}
        config = load_json(local_file(self.source.parent, path.name))

        def fail(target, reason):
            raise ValueError(f"{path}:{target}: {reason}")

        if (not isinstance(config, dict) or config.keys() != {"contract", "bindings"}
                or config["contract"] != "1.0" or not isinstance(config["bindings"], list)):
            fail("contract", 'expected only contract "1.0" and a bindings array')
        sections, bound, used = {}, {}, set()
        h2 = {f"#{heading.anchor}" for heading in self.headings if heading.level == 2}
        for position, binding in enumerate(config["bindings"], 1):
            if not isinstance(binding, dict):
                fail(position, "binding must be an object")
            target, kind = binding.get("target"), binding.get("kind")
            if not isinstance(target, str) or not isinstance(kind, str):
                fail(position, "target and kind must be strings")
            fields = {"target", "kind"}
            if kind == "workbench":
                fields.add("adapter")
            elif kind == "wide-figure":
                fields.add("reason")
                if not isinstance(binding.get("reason"), str) or not binding["reason"].strip():
                    fail(target, "wide-figure requires a reason to preserve original size")
            if binding.keys() != fields:
                fail(target, f"expected fields: {', '.join(sorted(fields))}")
            if kind in SECTION_KINDS:
                if target not in h2 or target in sections:
                    fail(target, "expected a unique H2 section target")
                sections[target] = kind
                continue
            if kind not in RESOURCE_KINDS:
                fail(target, f"unknown binding kind: {kind}")
            try:
                key = resolve_target(self.source.parent, target).key
            except (ValueError, OSError) as error:
                fail(target, error)
            refs = [ref for ref in self.references if ref.target.key == key]
            if key in used or len(refs) != 1 or not refs[0].standalone:
                fail(target, "expected one unique standalone link or image")
            ref = refs[0]
            image = ref.token.type == "image"
            if image != (kind == "wide-figure") or (kind != "source" and not ref.target.file):
                fail(target, f"incompatible resource for {kind}")
            if kind == "wide-figure" and not (ref.token.attrGet("title") or "").strip():
                fail(target, "wide-figure requires a Markdown image title for the scroll region")
            if ref.index in bound:
                fail(target, "multiple bindings on the same block")
            used.add(key)
            bound[ref.index] = binding
        return sections, bound

    def render(self):
        special = {}
        number = 0
        for ref in self.references:
            index = ref.index
            token, target = ref.token, ref.target
            binding = self.bound.get(index) if ref.standalone else None
            kind = binding["kind"] if binding else None
            try:
                if kind == "source":
                    label = self.md.renderer.renderInline(self.tokens[index].children[1:-1], self.md.options, {})
                    html = mar.render_source(self.checker, self.repo_root, self.source_sha, target.url,
                                             token.attrGet("title"), label, target.file, self.code_cue(index))
                    special[index - 1] = ("reading", html)
                    self.has_code_evidence = True
                elif token.type == "image":
                    alt = plain(token.children or [])
                    if not alt.strip():
                        raise ValueError("image needs descriptive alternative text")
                    token.attrSet("src", embedded_href(target, image=True))
                    if ref.standalone:
                        image = self.md.renderer.renderInline([token], self.md.options, {})
                        number += 1
                        special[index - 1] = figure(image, alt, token.attrGet("title"), binding, number,
                                                    self.unique_id(f"figure-{number}"), self.unique_id(f"caption-{number}"),
                                                    target.file.name)
                elif target.file:
                    token.attrSet("href", embedded_href(target))
                    token.attrSet("download", target.file.name)
                    if kind == "workbench":
                        link = self.md.renderer.renderInline(self.tokens[index].children, self.md.options, {})
                        special[index - 1] = ("workbench", mar.render_workbench(binding["adapter"], target.file, link, self.unique_id(f"matrix-{index}")))
            except (ValueError, OSError) as error:
                self.fail(self.line(index), f"{target.url}: {error}")

        body, toc = [], []
        self.options = []
        self.lab = None
        starts = [heading.index for heading in self.headings if heading.level == 2]
        sections = {heading.index: heading for heading in self.headings if heading.level == 2}
        for start, end in zip([0, *starts], [*starts, len(self.tokens)]):
            heading = sections.get(start)
            kind = self.sections.get(f"#{heading.anchor}") if heading else None
            if heading and not kind:
                number = f"{len(toc) + 1:02d}"
                self.tokens[start].attrSet("data-n", number)
                label = f"{number} {escape(heading.title)}"
                toc.append(f'<li><a href="#{heading.anchor}">{label}</a></li>')
                self.options.append(f'<option value="{heading.anchor}">{label}</option>')
            if self.lab is None:
                for index, (layout, _) in special.items():
                    if start <= index < end and layout == "workbench":
                        if heading:
                            self.lab = heading.anchor
                            break
                        self.lab = self.unique_id("mar-lab")
                        special[index] = (layout, f'<div id="{self.lab}" tabindex="-1">{special[index][1]}</div>')
                        break
            content = self.render_section(start, end, special, in_reading=bool(kind))
            if kind:
                label = escape(heading.title)
                if kind == "handout":
                    content = f'<article class="lds-handout">{content}</article>'
                style = "lds-answer" if kind == "answers" else "lds-disclosure"
                body.append(f'<div class="lds-reading lds-section"><details class="{style}" data-kind="'
                            f'{"answer" if kind == "answers" else "handout"}"><summary>{label}</summary>'
                            f'{content}</details></div>')
            else:
                body.append(content)
        return "\n".join(toc), "\n".join(body)

    def render_section(self, start, end, special, *, in_reading):
        body, reading = [], []

        def flush_reading():
            if reading:
                html = self.md.renderer.render(reading, self.md.options, {})
                classes = "source-context" if in_reading else "lds-reading source-context"
                if not body and not in_reading:
                    classes += " lds-section" if start else " lds-section lds-intro"
                body.append(f'<div class="{classes}">{html}</div>')
                reading.clear()

        index = start
        while index < end:
            token = self.tokens[index]
            if index in special:
                layout, html = special[index]
                if layout == "reading":
                    reading.append(raw(html))
                else:
                    flush_reading()
                    container = "lds-reading" if layout == "workbench" else "lds-wide"
                    body.append(f'<div class="{container}">{html}</div>')
                index += 3  # paragraph_open, inline, paragraph_close
                continue
            if start == 0 and token.type == "paragraph_open" and token.level == 0:
                intro = self.tokens[index + 1].content
                if intro.endswith("先写下你的判断。"):
                    token.attrSet("class", "lds-guide")
                elif intro.startswith("读完后，"):
                    token.attrSet("class", "lds-objectives")
            if token.type in {"fence", "code_block"}:
                reading.append(raw(self.code(index, token)))
            elif token.type == "table_open":
                cue = self.unique_id(f"table-scroll-{self.line(index)}")
                reading.append(raw(f'<p class="lds-scroll-cue" id="{cue}">表格超出区域时可横向滚动。</p>'
                                   '<div class="lds-table-scroll lds-local-scroll" tabindex="0" role="region"'
                                   f' aria-label="表格" aria-describedby="{cue}">'))
                token.attrSet("class", "lds-table")
                reading.append(token)
            elif token.type == "table_close":
                reading.extend((token, raw("</div>")))
            else:
                if token.type == "th_open":
                    token.attrSet("scope", "col")
                reading.append(token)
            index += 1
        flush_reading()
        return "\n".join(body)

    def code_cue(self, index):
        return self.unique_id(f"code-scroll-{self.line(index)}")

    def code(self, index, token):
        info = token.info.split()
        if len(info) != 2 or not re.fullmatch(r"[\w.+#-]+", info[0]) or info[1] not in ROLES:
            self.fail(self.line(index), "code needs a fence with 'language role' (command, signature, run-data, pseudocode)")
        language, kind = info
        label = ROLES[kind]
        block = mar.render_code(kind, label, token.content, self.code_cue(index), language)
        if kind == "pseudocode":
            self.has_code_evidence = True
            return f'<details class="lds-source source-evidence"><summary>{label}</summary>{block}</details>'
        return block


def walk(tokens):
    for token in tokens:
        yield token
        if token.children:
            yield from walk(token.children)


def plain(tokens):
    return "".join(token.content if token.type in {"text", "code_inline"} else " "
                   for token in walk(tokens) if token.type in {"text", "code_inline", "softbreak", "hardbreak"})


def raw(html):
    return Token("html_block", "", 0, content=html, block=True)


def embedded_href(target, *, image=False):
    url = embed(target, image=image)
    return f"{url}#{quote(target.fragment)}" if target.fragment else url


def figure(image, alt, title, binding, number, name, description, filename):
    caption = (title or "").strip() or alt
    # Keep an explicit author number. Alt text belongs in the expandable description.
    match = re.fullmatch(r"(图\s*\d+)\s*·\s*(.+)", caption)
    label, heading = match.groups() if match else (f"图 {number}", caption)
    if binding:
        media = (f'<div class="lds-figure-scroll" role="region" tabindex="0" '
                 f'aria-label="{escape(caption)}">{image}</div>')
    else:
        media = f'<div class="lds-figure-media">{image}</div>'
    hint = '' if binding else '<span class="mar-zoom-hint">点击放大镜，选择“原始尺寸”查看细节。</span>'
    layout = "wide" if binding else "reading"
    return layout, (f'<figure class="lds-figure" aria-labelledby="{name}" aria-describedby="{description}">'
                    f'<header class="lds-figure-header"><p class="lds-figure-number lds-meta">{escape(label)}</p>'
                    f'<h3 id="{name}">{escape(heading)}</h3>{hint}</header>{media}'
                    f'<figcaption><p class="lds-figure-caption" id="{description}">{escape(caption)}</p>'
                    '<details class="lds-figure-alternative"><summary>文字说明与来源</summary>'
                    f'<p>{escape(alt)}</p><p class="lds-figure-source">本课附件：{escape(filename)}</p>'
                    '</details></figcaption></figure>')
