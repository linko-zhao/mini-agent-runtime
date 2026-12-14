import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
COURSE = Path("docs/course-v2")
PLAN = Path("docs/refactoring/03-Learning-System-V2-Plan.md")
GATE_A = Path("docs/architecture/stages/R0-Acceptance.md")
MANIFEST = COURSE / "manifest.json"
INDEX = COURSE / "knowledge-map.json"
R0 = "78be98ad43752c007767bf1e66d4d8bd3e09ab59"
ARCHIVED_COURSE = ROOT / "docs/course-archive/main-2026-12-14/course-v2"

GIT_DIR = subprocess.check_output(
    ["git", "-C", str(ROOT), "rev-parse", "--absolute-git-dir"], text=True,
).strip()


class CourseMapCliTest(unittest.TestCase):
    def run_map(self, *args, root=ROOT):
        return subprocess.run(
            ["python3", str(ROOT / COURSE / "course_map.py"), "--root", str(root), *args],
            env={**os.environ, "GIT_DIR": GIT_DIR},
            capture_output=True, text=True,
        )

    def output(self, *args, root=ROOT):
        result = self.run_map(*args, root=root)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def make_snapshot(self, directory):
        root = Path(directory)
        for path in (PLAN, GATE_A, INDEX, Path("STATUS.md")):
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / path, target)
        for path in (MANIFEST, COURSE / "R0-Gate-B.md",
                     COURSE / "l01/index.html", COURSE / "l01/r0-source-excerpts.txt"):
            target = root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ARCHIVED_COURSE / path.relative_to(COURSE), target)
        status = root / "STATUS.md"
        text = status.read_text()
        self.assertIn("新一轮尚未发布；首个单元为 L01", text)
        status.write_text(text.replace(
            "新一轮尚未发布；首个单元为 L01", "**L01 v1.0 Published**", 1,
        ))
        return root

    def test_zero_publication_restarts_at_l01(self):
        check = self.output("check")
        self.assertEqual(check["publishedUnits"], [])
        ready = self.output("next")
        self.assertEqual((ready["status"], ready["unit"], ready["sourceSha"]), ("ready", "L01", R0))
        self.assertEqual(ready["knowledge"], ["K0", "K1", "K3"])
        self.assertEqual(ready["context"]["unitPrerequisites"], [])

    def test_next_prepares_l02_and_explains_why_k4_is_blocked(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.make_snapshot(directory)
            check = self.output("check", root=root)
            self.assertEqual(check["publishedUnits"], ["L01"])
            ready = self.output("next", root=root)
            self.assertEqual((ready["status"], ready["unit"], ready["sourceSha"]), ("ready", "L02", R0))
            inputs = ready["context"]
            self.assertEqual(inputs["unitPrerequisites"], ["L01"])
            self.assertEqual(inputs["knowledgePrerequisites"], {"K1": ["K0"]})
            self.assertIn("手推第二轮消息", inputs["objective"])
            self.assertIn("internal/runtime/protocol.go", inputs["sourcePaths"])
            self.assertEqual(inputs["evidence"], [{
                "source": str(GATE_A), "scenarioIds": ["R0-X01A", "R0-X01B", "R0-X02", "R0-X03"],
            }])
            blocked = self.output("next", "K4", root=root)
            self.assertEqual(blocked["status"], "blocked")
            self.assertEqual({item["stage"] for item in blocked["blockers"] if item["type"] == "engineering"},
                             {"R1a", "R1b"})
            self.assertEqual({sid for item in blocked["blockers"] for sid in item.get("scenarioIds", [])},
                             {"X02", "X03"})
            self.assertNotIn("context", blocked)

    def test_reads_changed_objective_and_does_not_skip_a_blocked_unit(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.make_snapshot(directory)
            plan = root / PLAN
            plan.write_text(plan.read_text().replace("手推第二轮消息", "解释第二轮消息"))
            self.assertIn("解释第二轮消息", self.output("next", root=root)["context"]["objective"])
            plan.write_text(plan.read_text().replace("运行机制型 | L01 |", "运行机制型 | L03 |")
                            .replace("架构设计型 | L02 |", "架构设计型 | L01 |"))
            blocked = self.output("next", root=root)
            self.assertEqual((blocked["status"], blocked["unit"]), ("blocked", "L02"))
            self.assertIn("L03", blocked["blockers"][0]["task"])

    def test_rejects_drift_instead_of_exporting_context(self):
        cases = (
            (INDEX, '"id": "K1"', '"id": "K0"', "duplicate knowledge index ID"),
            (PLAN, "运行机制型 | L01 |", "运行机制型 | L99 |", "unknown unit prerequisite L99"),
            (PLAN, "R0；K1 | 手推", "R0；K99 | 手推", "unknown knowledge topic K99"),
            (GATE_A, "R0-X02 | 非法", "R0-X02A | 非法", "Scenario R0-X02 absent"),
            (GATE_A, "R0-X03、R0-X04 |", "R0-X02、R0-X04 |", "duplicate accepted Scenario ID R0-X02"),
            (GATE_A, R0, "0" * 40, "Gate A baseline mismatch"),
            (MANIFEST, '"status": "published"', '"status": "draft"', "only published units"),
            (MANIFEST, R0, "c2eb890e549a39911880942c13b2cfb328b670f2", "sourceSha differs from Accepted"),
            (Path("STATUS.md"), "**L01 v1.0 Published**", "**L01 v2.0 Published**", "STATUS/manifest publication mismatch"),
        )
        for path, original, replacement, diagnostic in cases:
            with self.subTest(diagnostic=diagnostic), tempfile.TemporaryDirectory() as directory:
                root = self.make_snapshot(directory)
                target = root / path
                self.assertIn(original, target.read_text())
                target.write_text(target.read_text().replace(original, replacement, 1))
                result = self.run_map("check", root=root)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(diagnostic, result.stderr)
                self.assertEqual(result.stdout, "")

    def test_summary_label_does_not_replace_behavior_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            root = self.make_snapshot(directory)
            report = root / GATE_A
            text = report.read_text().replace("| 正常场景 |", "| R0-X02 |")
            report.write_text(text.replace("R0-X02 | 非法", "R0-X02A | 非法"))
            result = self.run_map("next", root=root)
            self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
            self.assertIn("Scenario R0-X02 absent", result.stderr)
            self.assertEqual(result.stdout, "")
