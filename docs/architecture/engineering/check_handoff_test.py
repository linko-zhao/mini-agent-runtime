import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent
CHECKER = ROOT / "check_handoff.py"
EXAMPLES = ROOT / "examples"


class HandoffCliTest(unittest.TestCase):
    def check(self, path):
        return subprocess.run(
            [sys.executable, str(CHECKER), "check", str(path)],
            text=True,
            capture_output=True,
            timeout=10,
        )

    def check_data(self, data):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "handoff.json"
            path.write_text(json.dumps(data), encoding="utf-8")
            return self.check(path)

    def test_r0_accepted_handoff_is_ready(self):
        result = self.check(EXAMPLES / "r0-accepted.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout),
            {"id": "R0-minimal-agent", "status": "ready", "blockers": []},
        )

    def test_unapproved_r1_handoff_is_blocked(self):
        result = self.check(EXAMPLES / "r1-unapproved.json")
        self.assertEqual(result.returncode, 1, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["status"], "blocked")
        for blocker in (
            "spec is not approved",
            "implementation is not authorized",
            "no authorized write paths",
            "missing successful result: regular",
            "handoff commit SHA is missing or invalid",
        ):
            self.assertIn(blocker, output["blockers"])

    def test_implementation_requires_every_evidence_category(self):
        original = json.loads((EXAMPLES / "r0-accepted.json").read_text())
        for category in ("regular", "race", "vet", "build", "architecture", "scenario"):
            with self.subTest(category=category):
                data = copy.deepcopy(original)
                data["testMatrix"] = [
                    item for item in data["testMatrix"] if item["category"] != category
                ]
                data["results"] = [
                    item for item in data["results"] if item["id"] != category
                ]
                result = self.check_data(data)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(
                    f"missing required test category: {category}",
                    json.loads(result.stdout)["blockers"],
                )

    def test_scope_must_stay_inside_authorized_paths(self):
        data = json.loads((EXAMPLES / "r0-accepted.json").read_text())
        data["scope"]["paths"] = ["personal/runtime"]
        result = self.check_data(data)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(
            "unauthorized scope path: personal/runtime",
            json.loads(result.stdout)["blockers"],
        )

    def test_repository_root_is_not_a_write_path(self):
        data = json.loads((EXAMPLES / "r0-accepted.json").read_text())
        data["scope"]["paths"] = ["personal/runtime"]
        for root in (".", "./", "././."):
            with self.subTest(root=root):
                data["authorization"]["writePaths"] = [root]
                result = self.check_data(data)
                self.assertEqual(result.returncode, 2, result.stdout)
                self.assertIn("authorization.writePaths[0]: unsafe", result.stderr)

    def test_zero_write_theory_requires_evidence_but_not_write_authorization(self):
        data = json.loads((EXAMPLES / "r0-accepted.json").read_text())
        data["kind"] = "theory"
        data["authorization"] = {
            "issue": "固定 R0 Gate A 证据；无需写入授权",
            "implementation": False,
            "writePaths": [],
        }
        data["scope"] = {"summary": "复盘唯一 Driver；不改文件", "paths": []}
        data["testMatrix"] = [{
            "id": "reasoning",
            "category": "theory",
            "command": "人工推演 R0-X01A 并核对 Gate A",
            "purpose": "解释唯一 Driver 怎样保持完整消息组",
        }]
        data["results"] = [{
            "id": "reasoning",
            "exitCode": 0,
            "sha": data["handoff"]["commitSha"],
            "evidence": "R0-X01A：第二轮收到完整且有序的消息组",
        }]
        result = self.check_data(data)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "ready")

        data["results"] = []
        result = self.check_data(data)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(json.loads(result.stdout)["blockers"], [
            "missing successful result: reasoning",
        ])

    def test_implementation_cannot_omit_scope_paths(self):
        data = json.loads((EXAMPLES / "r0-accepted.json").read_text())
        data["scope"]["paths"] = []
        result = self.check_data(data)
        self.assertEqual(result.returncode, 2, result.stdout)
        self.assertIn("scope.paths: expected a non-empty list", result.stderr)

    def test_result_sha_must_match_handoff_commit(self):
        data = json.loads((EXAMPLES / "r0-accepted.json").read_text())
        data["results"][0]["sha"] = "aecb602fa768b43aefa56b147d738ab00be69ec7"
        result = self.check_data(data)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn(
            "result SHA does not match handoff commit: regular",
            json.loads(result.stdout)["blockers"],
        )


if __name__ == "__main__":
    unittest.main()
