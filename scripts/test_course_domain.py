"""MAR-specific production boundaries. Never build or write a real lesson."""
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
