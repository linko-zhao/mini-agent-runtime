import base64
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
FIXTURES = ROOT / "scripts/fixtures/markdown-render"
BUILDER = ROOT / "scripts/build-course-preview.py"


class Node:
    def __init__(self, tag, attrs=(), parent=None):
        self.tag = tag
        self.attrs = dict(attrs)
        self.parent = parent
        self.children = []
        self.text = ""

    def has_class(self, name):
        return name in self.attrs.get("class", "").split()

    def content(self):
        return self.text + "".join(child.content() for child in self.children)

    def inside(self, ancestor):
        node = self.parent
        while node:
            if node is ancestor:
                return True
            node = node.parent
        return False


class Document(HTMLParser):
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}

    def __init__(self, html):
        super().__init__(convert_charrefs=True)
        self.root = Node("root")
        self.current = self.root
        self.nodes = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        node = Node(tag, attrs, self.current)
        self.current.children.append(node)
        self.nodes.append(node)
        if tag not in self.VOID:
            self.current = node

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in self.VOID:
            self.current = self.current.parent

    def handle_endtag(self, tag):
        node = self.current
        while node.parent and node.tag != tag:
            node = node.parent
        if node.parent:
            self.current = node.parent

    def handle_data(self, data):
        self.current.text += data

    def find(self, tag=None, cls=None, **attrs):
        return [node for node in self.nodes if (tag is None or node.tag == tag)
                and (cls is None or node.has_class(cls))
                and all(node.attrs.get(key.replace("_", "-")) == value for key, value in attrs.items())]


@unittest.skipUnless(importlib.util.find_spec("markdown_it"), "markdown-it-py is not installed")
class CourseRenderCliTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.candidate = self.root / "candidate"
        shutil.copytree(FIXTURES / "common", self.candidate)
        self.source = self.candidate / "content.md"
        self.output = self.root / "preview.html"

    def add_workspace(self):
        workspace = FIXTURES / "workspace"
        with self.source.open("a", encoding="utf-8") as out:
            out.write((workspace / "content.md").read_text(encoding="utf-8"))
        for name in ("render.json", "scenario.json"):
            shutil.copy(workspace / name, self.candidate / name)

    def build(self, builder=BUILDER, output=None):
        return subprocess.run(
            [sys.executable, str(builder), "--source", str(self.source),
             "--output", str(output or self.output)],
            cwd=ROOT, text=True, capture_output=True,
        )

    def built(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return Document(self.output.read_text(encoding="utf-8"))

    def reject(self, builder=BUILDER):
        original = b"existing valid preview\x00\xff"
        self.output.write_bytes(original)
        result = self.build(builder)
        self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertTrue(result.stderr.strip(), "error should identify the invalid input")
        self.assertEqual(self.output.read_bytes(), original)
        return result

    def edit_source(self, old, new):
        text = self.source.read_text(encoding="utf-8")
        self.assertIn(old, text)
        self.source.write_text(text.replace(old, new, 1), encoding="utf-8")

    def test_c01_headings_anchors_and_neutral_unbound_content(self):
        doc = self.built()
        self.assertEqual(len(doc.find("h1")), 1)
        for anchor in ("重复_标题", "重复_标题-1", "子标题_一", "讲义", "讲义细节", "参考答案"):
            self.assertEqual(len(doc.find(id=anchor)), 1, anchor)
        for anchor in ("子标题_一", "参考答案"):
            links = doc.find("a", href="#" + anchor)
            # Encoded links are also valid if they resolve to the same identifier.
            if not links:
                from urllib.parse import unquote
                links = [n for n in doc.find("a") if unquote(n.attrs.get("href", "")) == "#" + anchor]
            self.assertTrue(links, anchor)
        toc = [n.attrs.get("href") for n in doc.find("a") if n.attrs.get("href", "").startswith("#")]
        self.assertLess(toc.index("#重复_标题"), toc.index("#重复_标题-1"))

    def test_header_uses_plain_escaped_lesson_title_and_preserves_body_heading(self):
        self.edit_source("# 中性示例", "# **其他课程** `<input>` & 测试")
        doc = self.built()
        body, = doc.find("body")
        skip, header, shell = body.children[:3]
        self.assertTrue(skip.has_class("lds-skip-link"))
        self.assertEqual(doc.find("header", cls="lds-page-header"), [header])
        self.assertTrue(shell.has_class("lds-page-shell"))
        inner, = header.children
        self.assertTrue(inner.has_class("lds-header-inner"))
        brand, tools = inner.children
        self.assertTrue(brand.has_class("lds-brand") and tools.has_class("lds-header-tools"))
        course, title = brand.children
        self.assertEqual(course.text, "MAR")
        self.assertEqual(title.text, "其他课程 <input> & 测试")
        self.assertEqual(title.text, doc.find("title")[0].text)
        self.assertFalse(title.children)
        h1, = doc.find("h1")
        self.assertTrue(h1.inside(doc.find("main")[0]))
        self.assertEqual([node.tag for node in h1.children], ["strong", "code"])
        self.assertNotIn("--lds-header-height: 0px", doc.find("style")[0].text)

    def test_native_lds_shell_and_figure_assets_once_in_order(self):
        doc = self.built()
        toc, = doc.find("details", cls="lds-toc")
        self.assertEqual(toc.children[0].tag, "summary")
        script, = doc.find("script")
        style, = doc.find("style")
        self.assertGreater(doc.nodes.index(script), doc.nodes.index(doc.find("main")[0]))
        vendor = BUILDER.parent / "course_render/vendor"
        with ZipFile(vendor / "learning-design-system-0.3.0.zip") as assets:
            for node, names in ((style, ("styles/layout.css", "styles/controls.css", "diagrams/figure.css")),
                                (script, ("runtime/page-shell.js", "runtime/figure.js"))):
                previous = -1
                for name in names:
                    contents = assets.read(name).decode("utf-8")
                    self.assertEqual(node.text.count(contents), 1, name)
                    self.assertGreater(node.text.index(contents), previous)
                    previous = node.text.index(contents)

    def test_ordinary_images_in_body_and_disclosure_share_one_reading_per_image(self):
        self.add_workspace()
        self.change_bindings(lambda bindings: bindings.remove(next(
            item for item in bindings if item["kind"] == "wide-figure")))
        self.edit_source("### 讲义细节", "### 讲义细节\n\n![讲义图](flow.svg)")
        doc = self.built()
        self.assertFalse(doc.find(cls="lds-figure-scroll"))
        self.assertEqual(len(doc.find("figure")), 2)
        for figure in doc.find("figure"):
            self.assertEqual(sum(figure.inside(r) for r in doc.find(cls="lds-reading")), 1)
            header, media, caption = figure.children
            self.assertTrue(header.has_class("lds-figure-header"))
            self.assertTrue(media.has_class("lds-figure-media"))
            image, = media.children
            self.assertEqual(image.tag, "img")
            self.assertEqual(caption.tag, "figcaption")
            self.assertEqual(caption.children[0].text, image.attrs.get("title", image.attrs["alt"]))

    def test_c02_c03_semantic_elements_and_closed_bindings(self):
        self.add_workspace()
        doc = self.built()
        for tag in ("blockquote", "ul", "table", "figure"):
            self.assertTrue(doc.find(tag), tag)
        self.assertTrue(doc.find("table", cls="lds-table"))
        for kind in ("command", "signature", "run-data", "pseudocode"):
            self.assertTrue(doc.find("pre", data_code_kind=kind), kind)
        self.assertIn("  inspect input\n  return result", doc.root.content())
        for text in ("保留核心说明", "讲义内容只出现一次", "答案内容只出现一次"):
            self.assertEqual(doc.root.content().count(text), 1)
        for anchor in ("讲义", "参考答案"):
            heading = doc.find(id=anchor)[0]
            self.assertTrue(any(heading.inside(d) for d in doc.find("details") if "open" not in d.attrs), anchor)
        pseudo = doc.find("pre", data_code_kind="pseudocode")[0]
        self.assertTrue(any(pseudo.inside(d) for d in doc.find("details") if "open" not in d.attrs))
        self.assertTrue(doc.find("details", cls="source-evidence"))
        self.assertNotIn("open", doc.find("details", cls="source-evidence")[0].attrs)

    def test_c04_embedded_resources_and_static_simulation(self):
        self.add_workspace()
        doc = self.built()
        self.assertTrue(any(n.attrs.get("src", "").startswith("data:image/") for n in doc.find("img")))
        evidence, = doc.find("details", cls="source-evidence", data_path="go.mod")
        self.assertEqual((evidence.attrs.get("data-start"), evidence.attrs.get("data-end")), ("1", "3"))
        self.assertIn("module github.com/linko-zhao/mini-agent-runtime", evidence.content())
        self.assertIn("go 1.27.0", evidence.content())
        for text in ("模拟", "fixture input", "fixture question", "fixture evidence", "first snapshot", "second snapshot"):
            self.assertIn(text, doc.root.content())
        self.assertTrue(doc.find("section", cls="lds-workbench-panel"))
        scroll, = doc.find(cls="lds-figure-scroll", role="region", tabindex="0", aria_label="请求执行流程")
        self.assertTrue(scroll.parent.parent.has_class("lds-wide"))
        self.assertFalse(scroll.has_class("lds-figure-media"))
        alternative, = doc.find("details", cls="lds-figure-alternative")
        self.assertIs(alternative.parent.parent, scroll.parent)
        self.assertIn("示例请求先进入执行阶段，再产生确认。", alternative.content())
        self.assertTrue(any("data-mar-static" in n.attrs for n in doc.find("details")))

    def test_local_excerpt_is_linked_and_checked_against_single_fixed_line(self):
        self.add_workspace()
        config = json.loads((self.candidate / "render.json").read_text(encoding="utf-8"))
        fixed = next(binding["target"] for binding in config["bindings"] if binding["kind"] == "source")
        self.edit_source(f"[固定源码]({fixed})", f'[源码附件](excerpt.txt "{fixed.removesuffix("-L3")}")')
        self.change_bindings(lambda bindings: next(b for b in bindings if b["kind"] == "source").update(target="./excerpt.txt"))
        excerpt = self.candidate / "excerpt.txt"
        raw = b"module github.com/linko-zhao/mini-agent-runtime\r\n"
        excerpt.write_bytes(raw)
        doc = self.built()
        download, = doc.find("a", download="excerpt.txt")
        self.assertEqual(base64.b64decode(download.attrs["href"].split(",", 1)[1]), raw)
        self.assertEqual(len(doc.find("a", href=fixed.removesuffix("-L3"))), 1)
        excerpt.write_text("different content\n", encoding="utf-8")
        self.assertIn("does not match fixed source", self.reject().stderr)

    def test_symlink_outside_candidate_is_not_embedded(self):
        escaped = self.root / "escaped.svg"
        (self.candidate / "flow.svg").rename(escaped)
        (self.candidate / "flow.svg").symlink_to(escaped)
        self.assertIn("escapes candidate", self.reject().stderr)

    def test_fixed_document_anchor_and_code_example_preserve_source_evidence(self):
        self.add_workspace()
        sha = "78be98ad43752c007767bf1e66d4d8bd3e09ab59"
        evidence = f"https://github.com/linko-zhao/mini-agent-runtime/blob/{sha}/docs/architecture/stages/R0-Acceptance.md#行为证据"
        with self.source.open("a", encoding="utf-8") as stream:
            stream.write(f"\n[验收记录]({evidence})\n\n```text run-data\n- sourceSha: `{'0' * 40}`\n```\n")
        doc = self.built()
        self.assertEqual(len(doc.find("a", href=evidence)), 1)
        self.assertEqual(len(doc.find("details", data_path="go.mod")), 1)

    def test_raster_requires_decodable_content(self):
        from PIL import Image

        for suffix in ("png", "jpg", "gif"):
            with self.subTest(suffix=suffix):
                self.source.write_text(f"# 图片示例\n\n![绿色方块](asset.{suffix})\n", encoding="utf-8")
                asset = self.candidate / f"asset.{suffix}"
                Image.new("RGB", (2, 3), "green").save(asset)
                self.assertEqual(len(self.built().find("img", alt="绿色方块")), 1)
                asset.write_bytes(asset.read_bytes()[:8])
                self.assertIn("image:", self.reject().stderr)

    def test_c05_invalid_inputs_do_not_overwrite(self):
        cases = {
            "missing resource": lambda: self.edit_source("flow.svg", "missing.svg"),
            "path escape": lambda: self.edit_source("flow.svg", "../escape.svg"),
            "malformed scenario": lambda: (self.candidate / "scenario.json").write_text('{"scenarioId": "only"}', encoding="utf-8"),
            "missing prediction feedback": lambda: (self.candidate / "scenario.json").write_text(
                (FIXTURES / "workspace/scenario.json").read_text(encoding="utf-8").replace('"feedback":', '"unknown":'),
                encoding="utf-8"),
            "duplicate JSON keys": lambda: (self.candidate / "render.json").write_text('{"contract":"1.0","contract":"1.0","bindings":[]}', encoding="utf-8"),
            "non-finite JSON": lambda: (self.candidate / "render.json").write_text('{"contract":"1.0","bindings":[],"extra":NaN}', encoding="utf-8"),
            "remote image": lambda: self.edit_source("flow.svg", "https://example.com/a.svg"),
            "raw html": lambda: self.edit_source("保留核心说明", "<script>alert(1)</script>"),
            "dangerous URI": lambda: self.edit_source("#%E5%AD%90%E6%A0%87%E9%A2%98_%E4%B8%80", "javascript:alert(1)"),
            "missing code role": lambda: self.edit_source("bash command", "bash"),
            "unknown code role": lambda: self.edit_source("bash command", "bash unknown"),
            "unknown kind": lambda: self.change_bindings(lambda b: b[0].update(kind="unknown")),
            "unknown adapter": lambda: self.change_bindings(lambda b: b[-1].update(adapter="unknown")),
            "unknown top-level field": lambda: (self.candidate / "render.json").write_text('{"contract":"1.0","bindings":[],"extra":true}', encoding="utf-8"),
            "colliding anchor": lambda: self.edit_source("## 讲义", "## 重复_标题-1"),
            "empty anchor": lambda: self.edit_source("## 讲义", "## !!!"),
            "skipped heading level": lambda: self.edit_source("### 子标题_一", "#### 子标题_一"),
            "duplicate target": lambda: self.change_bindings(lambda b: b.append(dict(b[0]))),
            "ambiguous target": lambda: self.edit_source('](flow.svg "请求执行流程")', '](flow.svg "请求执行流程")\n\n![再次展示](flow.svg)'),
            "missing wide reason": lambda: self.change_bindings(lambda b: b[2].pop("reason")),
            "empty wide reason": lambda: self.change_bindings(lambda b: b[2].update(reason="  ")),
            "missing wide name": lambda: self.edit_source(' "请求执行流程"', ""),
            "unknown binding field": lambda: self.change_bindings(lambda b: b[0].update(extra=True)),
            "unsafe svg": lambda: (self.candidate / "flow.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>', encoding="utf-8"),
        }
        for name, mutate in cases.items():
            with self.subTest(name=name):
                shutil.rmtree(self.candidate)
                shutil.copytree(FIXTURES / "common", self.candidate)
                self.add_workspace()
                mutate()
                self.reject()

    def change_bindings(self, mutate):
        path = self.candidate / "render.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        mutate(data["bindings"])
        path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    def test_c05_bad_vendor_digest_does_not_overwrite(self):
        scripts = self.root / "isolated-builder" / "scripts"
        shutil.copytree(ROOT / "scripts", scripts, ignore=shutil.ignore_patterns("__pycache__", "fixtures"))
        archive = scripts / "course_render/vendor/learning-design-system-0.3.0.zip"
        with archive.open("ab") as out:
            out.write(b"tampered")
        result = self.reject(scripts / "build-course-preview.py")
        self.assertRegex(result.stderr.lower(), r"vendor|sha|digest|checksum")

    def test_c06_repeatable_and_protected_outputs_rejected(self):
        self.add_workspace()
        self.built()
        first = self.output.read_bytes()
        self.built()
        self.assertEqual(self.output.read_bytes(), first)
        for target in (ROOT / "docs/course-v2/index.html", self.candidate / "preview.html"):
            with self.subTest(target=target):
                before = target.read_bytes() if target.exists() else None
                result = self.build(output=target)
                self.assertNotEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertEqual(target.read_bytes() if target.exists() else None, before)


if __name__ == "__main__":
    unittest.main()
