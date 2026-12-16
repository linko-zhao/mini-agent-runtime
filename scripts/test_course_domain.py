"""MAR-specific production boundaries. Never build or write a real lesson."""
import hashlib
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import course_domain as mar

ROOT = Path(__file__).resolve().parents[1]
R0 = "78be98ad43752c007767bf1e66d4d8bd3e09ab59"


class MarProduction(unittest.TestCase):
    def test_accepted_selection_is_ordered_and_authorized(self):
        auth = dict(lessons=["L01", "L02"], baseline=R0)
        current = mar.select(ROOT, "next", auth)
        self.assertTrue(current["eligible"], current["reason"])
        self.assertEqual(current["lessonId"], "L01")
        for name, changed in (("L02", {}), ("L01", dict(lessons=["L02"])), ("next", dict(baseline="0"*40))):
            with self.subTest(name=name, changed=changed):
                rejected = mar.select(ROOT, name, {**auth, **changed})
                self.assertFalse(rejected["eligible"])
                self.assertIsNone(rejected["lessonId"])
                self.assertTrue(rejected["reason"])

    def test_false_ready_cannot_substitute_for_handoff(self):
        record = mar.load_json(ROOT / mar.HANDOFF)
        record["handoff"]["commitSha"] = "0"*40
        with patch.object(mar, "load_json", return_value=record):
            selection = mar.select(ROOT, "next", dict(lessons=["L01"], baseline=R0))
        self.assertFalse(selection["eligible"])
        self.assertIn("handoff", selection["reason"])

    def test_each_review_has_a_matrix(self):
        for role in mar.CHECKS:
            ids = mar.required_checks(role, "L01")
            self.assertTrue(ids)
            self.assertEqual(len(ids), len(set(ids)))
            if role in ("functional", "visual"):
                self.assertTrue({"C07", "C08", "zoom-200", "reduced-motion", "no-js"} <= set(ids))
        with self.assertRaises(ValueError):
            mar.required_checks("unknown", "L01")

    def test_build_receives_locked_inputs_and_separate_outputs(self):
        inputs = mar.build_inputs(ROOT, "L01")
        self.assertIn(f"{mar.VENDOR}/vendor-lock.json", inputs)
        self.assertIn(mar._archive(ROOT), inputs)
        self.assertIn("scripts/course_render/scenario.js", inputs)
        self.assertNotIn(mar._source("L01"), inputs)
        commands = mar.build_commands(ROOT, "L01", Path("/isolated"))
        self.assertEqual([a[-1] for a in commands if "--output" in a],
                         ["/isolated/preview.html", "/isolated/repeat.html"])
        self.assertIn("docs/course-archive", mar.protected_paths(ROOT))
        self.assertIn("docs/course-v2/l01-candidate/REVIEW.md", mar.protected_paths(ROOT))

    def test_freeze_verifies_module_and_all_declared_inputs(self):
        # Independent synthetic lesson, with an actual Git baseline and test dependency.
        with tempfile.TemporaryDirectory() as directory:
            repo = Path(directory)
            source = repo / mar._source("L01")
            source.parent.mkdir(parents=True)
            for name in [mar.GATE, "scripts/check-course-structure.py", "go.mod"]:
                (repo / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, repo / name)
            for name in ["cmd", "internal", "integration"]:
                shutil.copytree(ROOT / name, repo / name)
            (source.parent / "DESIGN.md").write_text("historical")
            (source.parent / "REVIEW.md").write_text("historical")
            (source.parent / "note.txt").write_text("fixture")
            source.write_text(f"# L01 fixture\n\n- baseSha: `{R0}`\n- sourceSha: `{R0}`\n\n[note](note.txt)\n")
            git = subprocess.check_output(["git", "rev-parse", "--absolute-git-dir"], cwd=ROOT, text=True).strip()
            run = mar._run

            def checked_run(root, *args):
                if args[:2] == ("git", "rev-parse"):
                    return R0.encode()
                return run(root, *args)

            with patch.dict(os.environ, GIT_DIR=git), patch.object(mar, "_run", checked_run), \
                    patch.object(mar, "_selection", return_value=dict(unit="L01", sourceSha=R0)):
                names = mar.candidate_files(repo, "L01")
                self.assertIn("integration/runtime_test.go", names)
                self.assertIn(mar.GATE, names)
                self.assertIn("docs/course-v2/l01-candidate/note.txt", names)
                self.assertFalse(any(Path(n).name in mar.RECORDS for n in names))
                (repo / "integration/runtime_test.go").write_text("changed")
                with self.assertRaisesRegex(ValueError, "engineering original differs"):
                    mar.candidate_files(repo, "L01")
                (source.parent / "unused.json").write_text("{}")
                with self.assertRaisesRegex(ValueError, "undeclared attachment"):
                    mar.candidate_files(repo, "L01")
                (source.parent / "alias").symlink_to("note.txt")
                with self.assertRaisesRegex(ValueError, "symlink"):
                    mar.candidate_files(repo, "L01")


class SmokeEvidence(unittest.TestCase):
    heading = ('<title>示例 &amp; Test</title><header class="lds-page-header">'
               '<div class="lds-header-inner"><div class="lds-brand"><strong class="mar-course-name">MAR</strong>'
               '<span class="mar-lesson-title">示例 &amp; Test</span></div><div class="lds-header-tools">'
               '<select class="lds-compact-nav"><option value="">目录</option><option value="one">One</option></select></div>'
               '</div></header><main><h1>示例 &amp; <code>Test</code></h1>').encode()
    html = heading.replace(b'<select', b'<a class="lds-header-lab"></a><select') + ('<h2 id="one">One</h2><figure><img></figure>'
            '<details><figure><img></figure></details>'
            '<section aria-label="模拟回放：A" data-mar-scenario="{}"><a download="a.json"></a></section></main>').encode()

    def observations(self, media=True):
        rows = []

        def record(step, **result):
            rows.append(dict(step=step, result=result))

        def header(w, h, y):
            top = 0 if h > 640 else -y
            return dict(title="示例 & Test", visible=True, header=[0, top, w, top+65],
                        position="sticky" if h > 640 else "static")

        zoom = (320, 402)
        boundaries = [(w, 900) for w in (480, 481, 767, 768, 1199, 1200)]
        boundaries.extend((1200, h) for h in (639, 640, 641))
        for w, h in (*mar._VIEWPORTS, (1440, 900), *boundaries, zoom):
            size = dict(width=w, height=h)
            record("native zoom after" if (w, h) == zoom else "initial", **size)
            for no_js in ([False, True] if (w, h) == (320, 900) else [False]):
                if no_js:
                    record("no-js", **size)
                for phase, y in zip(("start", "middle", "end", "toc", "fragment"), (0, 50, 100, 70, 70)):
                    nav = dict(target="#one", rect=[10, 66, 210, 95], focused=not no_js) if y == 70 else {}
                    record("header", phase=phase, y=y, noJS=no_js, error=None,
                           **header(w, h, y), **size, **nav)
            if (w, h) in boundaries:
                continue
            record("cards", count=1, invalid=-1, **size)
            if media:
                for index in range(2):
                    for close in ("button", "Escape"):
                        record("viewer", index=index, close=close, focused=True, delta=1, **size)
            if w == 1440:
                continue
            frames = []
            for name in ("down", "up", "fast-down", "fast-up"):
                for y in ((0, 100) if name.endswith("down") else (100, 0)):
                    boxes = [[20, 10-y, 210, 40-y]] if media else []
                    frames.append({**header(w, h, y), "pass": name, "y": y, "left": 15, "centers": [w/2],
                                   "images": boxes, "benches": boxes, "current": "#one", "expected": "#one"})
            record("scroll", sticky=w >= 1200, minLeft=15, maxLeft=15, maxOffset=0,
                   frames=frames, error=None, **size)
        if media:
            wide = dict(width=694, rows=1, overflow=0)
            narrow = dict(width=282, rows=1, overflow=0)
            record("reflow", scenarioId="A", file="a.json", widths=[1440, 320, 1024, 1440],
                   sizes=[wide, narrow, wide, wide], preserved=True)
        return rows

    def test_complete_and_plain_pages(self):
        mar.validate_smoke(self.observations(), self.html)
        mar.validate_smoke(self.observations(False), self.heading + b'<h2 id="one">One</h2></main>')

    def test_historical_header_and_reflow_require_exact_bytes(self):
        legacy = (self.html.replace(b'<div class="lds-brand">', b'').split(b'</span>')[0]
                  + b'</span></div></header><main>' + self.html.split(b'<main>')[1])
        rows = self.observations()
        reflow = next(row["result"] for row in rows if row["step"] == "reflow")
        reflow["sizes"][1]["rows"] = 2
        with patch.object(mar, "_HISTORICAL_L01", {hashlib.sha256(legacy).hexdigest()}):
            mar.validate_smoke(rows, legacy)
            with self.assertRaisesRegex(ValueError, "native header"):
                mar.validate_smoke(rows, legacy + b" ")
            with self.assertRaisesRegex(ValueError, "reflow"):
                mar.validate_smoke(rows, self.html)
            with self.assertRaisesRegex(ValueError, "reflow"):
                mar.validate_smoke(self.observations(), legacy)

    def test_native_header_required(self):
        for html in (self.html[self.html.index(b"<main>"):], self.html.replace(b"lds-page-header", b"other"),
                     self.html.replace(b'<strong class="mar-course-name">MAR</strong>', b""),
                     self.html.replace(b"MAR", b"OTHER"),
                     self.html.replace(b"mar-course-name", b"other"),
                     self.html.replace(b"</header>", b'<div class="lds-header-inner"></div></header>'),
                     self.html.replace(b"<strong", b"</div><strong"),
                     self.html.replace(b"mar-lesson-title", b"other"), self.html.replace(b"Test", b"A", 1),
                     self.html.replace(b"<code>Test", b"<code>B")):
            with self.subTest(html=html), self.assertRaisesRegex(ValueError, "native header"):
                mar.validate_smoke(self.observations(), html)

    def test_header_landings_and_breakpoints(self):
        for height, phase, changes in [
            (640, "middle", dict(position="sticky")), (639, "end", dict(header=[0, 0, 1200, 65])),
            (641, "end", dict(position="static")), (641, "start", dict(title="other")),
            (641, "middle", dict(y=0)), (641, "end", dict(error="hidden")),
            (402, "fragment", dict(target="#wrong")), (844, "toc", dict(focused=False)),
            (844, "fragment", dict(rect=[0, 50, 200, 70])), (640, "toc", dict(rect=[0, 610, 200, 660])),
        ]:
            with self.subTest(height=height, phase=phase, changes=changes), self.assertRaises(ValueError):
                rows = self.observations()
                next(r for r in (row["result"] for row in rows if row["step"] == "header")
                     if r["height"] == height and r["phase"] == phase).update(changes)
                mar.validate_smoke(rows, self.html)
        with self.assertRaises(ValueError):
            mar.validate_smoke([r for r in self.observations() if r["result"].get("height") != 640], self.html)

    def test_missing_or_failed_observations(self):
        for step in ("viewer", "cards", "scroll", "reflow", "header", "no-js"):
            with self.subTest(missing=step), self.assertRaises(ValueError):
                rows = self.observations()
                rows.remove(next(r for r in reversed(rows) if r["step"] == step))
                mar.validate_smoke(rows, self.html)
        for step, changes in [
            ("viewer", dict(focused=False)), ("viewer", dict(delta=2)), ("viewer", dict(index=1)),
            ("reflow", dict(preserved=False)), ("reflow", dict(scenarioId="B")),
            ("reflow", dict(file="other.json")), ("cards", dict(invalid=0)), ("cards", dict(count=0)),
            ("scroll", dict(error="drift")), ("scroll", dict(sticky=False)),
            ("frame", dict(header=None)), ("frame", dict(header=[0, 2, 1920, 67])),
            ("frame", dict(visible=False)), ("frame", dict(title="other")),
            ("frame", dict(current="#wrong")), ("frame", dict(centers=[962])),
            ("frame", dict(images=[])), ("frame", dict(left=18)), ("frame", dict(y=90)),
        ]:
            with self.subTest(step=step, changes=changes), self.assertRaises(ValueError):
                rows = self.observations()
                probe = "scroll" if step == "frame" else step
                result = next(r["result"] for r in rows if r["step"] == probe)
                if step == "frame":
                    result = result["frames"][0]
                result.update(changes)
                mar.validate_smoke(rows, self.html)
