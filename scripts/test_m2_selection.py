"""Pure S1 examples. No controller, selection CLI, renderer or course writes."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from uuid import uuid4

import course_domain as D

ROOT = Path(__file__).resolve().parents[1]
M = D._module("course_map", D.MAP)
SHA = M.R0_SHA
PROOF = "e" * 64


def fixture(roots, main, *, lesson="B", target="plain", resource="src"):
    units, lessons = [], []
    for uid, name, before in (("Prior", "Start", []), ("U", lesson, ["Prior"]), ("V", "C2", ["U"])):
        units.append(dict(unitId=uid, stageId="G", level="base", kind="theory", knowledge=["K"],
                          legacyIds=[dict(id="old", version="v1", first=1, last=1)], segments=1,
                          scenarioIds=[], prerequisites=dict(knowledge=["K"], handoff=before, publish=before)))
        lessons.append(dict(lessonId=name, version="1", parts=[[uid, 1]], capacity=1))
    graph = dict(courseId="C", version="g1", units=units, lessons=lessons, knowledge={"K": []},
                 stages=["G"], retired=[])
    page = target != "content"
    auth = dict(contract="m2.v1", main=main, baseline=main, roots=roots, lessons=[lesson, "C2"],
                resources={lesson: resource, "C2": "second"}, target=target, build=page,
                builder="toolkit" if page else None, mode="single" if page else None, render=None,
                mappingDigest=D._digest(graph), courseId="C")
    ctx = dict(graph=graph, main=main, lock=None, runId=str(uuid4()), gateVersion="1", builder="toolkit",
               engineering={"G": dict(sourceSha=main, kind="theory", approval=PROOF, units=["Prior", "U", "V"])},
               facts=dict(knowledge={"K": PROOF}, handoff={"Prior": PROOF}),
               toolLock=PROOF, environment=PROOF,
               states={lesson: dict(version="1", courseId="C", target=target, content="Draft", candidateId=PROOF)})
    return auth, ctx


class Selection(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "main"
        self.roots = {k: str(self.repo.parent / k) for k in ("main", "git", "log", "temp", "out")}
        for root in self.roots.values():
            Path(root).mkdir()
        self.reset()

    def reset(self, target="plain"):
        self.auth, self.ctx = fixture(self.roots, SHA, target=target)
        self.graph = self.ctx["graph"]
        self.state = self.ctx["states"]["B"]

    def bind(self):
        self.auth["mappingDigest"] = D._digest(self.graph)

    def choose(self, lesson="next", fixed=None):
        return D.select(self.repo, lesson, self.auth, context=self.ctx, selection=fixed)

    def test_fixed_recheck(self):
        first = self.choose()
        self.assertEqual(first, self.choose("B"))
        self.assertEqual([q["ok"] for q in first["qualifications"].values()], [True, False, False, False])
        fixed = first["selection"]
        for role in D.CHECKS:
            self.assertTrue(D.required_checks(role, "B", selection=fixed))
        self.assertRaises(ValueError, D.required_checks, "author", "C2", selection=fixed)
        self.assertEqual(fixed["runId"], self.ctx["runId"])
        self.ctx["runId"] = self.ctx["lock"] = str(uuid4())
        self.assertRaisesRegex(ValueError, "S1", self.choose, "B", fixed)
        self.ctx["runId"] = fixed["runId"]
        self.ctx["lock"] = "another"
        self.assertRaises(ValueError, self.choose, "next", fixed)
        self.ctx["lock"] = self.ctx["runId"]
        self.assertRaises(ValueError, self.choose)
        self.assertRaises(ValueError, self.choose, "C2", fixed)
        self.state.update(content="Content Ready", approval=PROOF)
        second = self.choose(fixed=fixed)
        self.assertEqual(fixed, second["selection"])
        self.assertEqual([q["ok"] for q in second["qualifications"].values()], [True, True, False, False])
        self.state.update(page="Verified", pageId=PROOF)
        self.ctx["facts"]["handoff"]["U"] = PROOF
        self.assertEqual(self.choose(fixed=fixed)["selection"], fixed)
        self.ctx["lock"] = None
        self.assertEqual(self.choose()["selection"]["lessonId"], "C2")
        self.ctx["lock"] = self.ctx["runId"]
        self.ctx["facts"]["handoff"].pop("Prior")
        self.assertRaisesRegex(ValueError, "S1.*handoff:Prior", self.choose, "B", fixed)
        self.ctx["facts"]["handoff"]["Prior"] = "d" * 64
        self.assertRaisesRegex(ValueError, "S1.*handoff:Prior", self.choose, "next", fixed)
        self.ctx["facts"]["handoff"]["Prior"] = PROOF
        self.graph["version"] = "g2"
        self.bind()
        self.assertRaisesRegex(ValueError, "S1", self.choose, "B", fixed)

    def test_guard_binds_lesson_parts(self):
        fixed = self.choose()["selection"]
        forged = dict(fixed, lessonId="C2", resourceRoot="second")
        for role in D.CHECKS:
            self.assertRaisesRegex(ValueError, "S1", D.required_checks, role, "C2", selection=forged)
            self.assertRaisesRegex(ValueError, "S1", D.required_checks, role, "B",
                                   selection=dict(fixed, parts=[["V", 1]]))
        self.assertRaisesRegex(ValueError, "S1", D._source, "B", selection=dict(fixed, version="2"))
        self.ctx["facts"]["handoff"]["U"] = PROOF
        self.assertEqual(self.choose()["selection"]["lessonId"], "B")
        self.auth["enter"] = "C2"
        self.assertRaisesRegex(ValueError, "S1", self.choose)
        self.assertRaisesRegex(ValueError, "S1", self.choose, "C2")
        self.auth.pop("enter")
        for invalid in ("outer", "AAAAAAAA-AAAA-4AAA-8AAA-AAAAAAAAAAAA", "0"*32):
            self.ctx["runId"] = invalid
            self.assertRaisesRegex(ValueError, "S1", self.choose)

    def test_only_progressable_page(self):
        self.ctx["facts"]["handoff"]["U"] = PROOF
        fixed = self.choose()["selection"]
        for source, key in ((self.auth, "build"), (self.ctx, "toolLock"), (self.ctx, "environment")):
            old = source.pop(key)
            self.state["content"] = "Draft"
            self.assertEqual(self.choose()["selection"]["lessonId"], "B")
            self.state.update(content="Content Ready", approval=PROOF)
            self.assertIsNone(self.choose("B")["selection"])
            self.assertEqual(self.choose()["selection"]["lessonId"], "C2")
            if source is self.ctx:
                self.ctx["lock"] = self.ctx["runId"]
                self.assertEqual(self.choose(fixed=fixed)["selection"], fixed)
                self.ctx["lock"] = None
            source[key] = old

    def test_four_qualifications(self):
        self.reset("domain")
        self.auth["publish"] = dict(B=PROOF)
        self.ctx["transaction"] = PROOF
        self.ctx["facts"]["publish"] = dict(Prior=PROOF)
        fixed = self.choose()["selection"]
        self.ctx["lock"] = self.ctx["runId"]
        self.state.update(content="Content Ready", approval=PROOF, materials=PROOF, professional=PROOF,
                          practice=PROOF, transfer=PROOF, page="Verified", pageId=PROOF,
                          delivery="Delivered", deliveryId=PROOF)
        self.assertTrue(all(q["ok"] for q in self.choose(fixed=fixed)["qualifications"].values()))
        for obj, keys, axis in ((self.ctx, "builder environment toolLock", "build"),
                                (self.state, "approval candidateId version", "build"),
                                (self.state, "professional practice transfer materials page pageId", "handoff"),
                                (self.ctx, "transaction", "publish"), (self.state, "delivery deliveryId", "publish"),
                                (self.ctx["facts"]["publish"], "Prior", "publish")):
            for key in keys.split():
                with self.subTest(key=key):
                    prior = obj.pop(key)
                    q = self.choose(fixed=fixed)["qualifications"][axis]
                    self.assertFalse(q["ok"])
                    self.assertTrue(q["missing"] and q["resume"])
                    obj[key] = prior
        self.ctx["lock"] = None
        for key, axis in (("build", "build"), ("publish", "publish")):
            self.auth.pop(key)
            self.assertFalse(self.choose("B")["qualifications"][axis]["ok"])
        self.reset("content")
        self.state.update(content="Content Ready", approval=PROOF, materials=PROOF, professional=PROOF,
                          practice=PROOF, transfer=PROOF)
        q = self.choose("B")["qualifications"]
        self.assertTrue(q["handoff"]["ok"])
        self.assertFalse(q["build"]["ok"])

    def test_missing_evidence(self):
        self.graph["units"][1]["prerequisites"]["practice"] = ["Prior"]
        self.bind()
        self.ctx["facts"]["practice"] = dict(Prior=PROOF)
        self.assertTrue(self.choose("B")["selection"])
        for obj, key in ((self.ctx["facts"], "knowledge"), (self.ctx["facts"], "handoff"),
                         (self.ctx["facts"], "practice"), (self.ctx["engineering"], "G")):
            value = obj.pop(key)
            for name in ("B", "next"):
                result = self.choose(name)
                self.assertIsNone(result["selection"])
                self.assertEqual(result["rejected"]["B"]["qualifications"]["content"]["resume"], "S1")
            obj[key] = value

    def test_levels(self):
        for level in ("advanced", "expert"):
            self.reset()
            self.graph["units"][2].update(level=level, checkpoint="U")
            self.bind()
            self.ctx["facts"]["handoff"]["U"] = PROOF
            self.assertEqual(self.choose()["selection"]["lessonId"], "B")
            self.assertIsNone(self.choose("C2")["selection"])
            self.auth["enter"] = "C2"
            self.ctx["checkpoint"] = dict(unitId="U", snapshot=PROOF, isolation=PROOF)
            self.auth["checkpoint"] = dict(self.ctx["checkpoint"], snapshot="b" * 64)
            self.assertIsNone(self.choose("C2")["selection"])
            self.auth["checkpoint"] = self.ctx["checkpoint"].copy()
            self.ctx["facts"]["handoff"].pop("U")
            self.assertIsNone(self.choose("C2")["selection"])
            self.ctx["facts"]["handoff"]["U"] = PROOF
            fixed = self.choose("C2")["selection"]
            current = dict(checkpoint=self.ctx["checkpoint"], quarantine=PROOF, normal=PROOF, fault=PROOF)
            for outcome in ("completed", "aborted", "failed"):
                self.assertEqual(D.return_to_base(fixed, current, outcome), self.auth["checkpoint"])
            for key in ("normal", "fault", "quarantine"):
                self.assertRaisesRegex(ValueError, "S1", D.return_to_base, fixed, dict(current, **{key: None}), "failed")
            current["checkpoint"]["snapshot"] = "0" * 64
            self.assertRaisesRegex(ValueError, "S1", D.return_to_base, fixed, current, "failed")

    def test_composition_and_authority(self):
        units, lessons = self.graph["units"], self.graph["lessons"]
        units[1]["segments"] = units[1]["legacyIds"][0]["last"] = 2
        lessons[2].update(parts=[["U", 2], ["V", 1]], capacity=2)
        self.assertIn(("C2", "U", 2), D.legacy_lookup(self.graph, "v1", "old"))
        for obj, key, value in ((lessons[2], "parts", [["V", 1]]), (lessons[2], "capacity", 1),
                                (lessons[2], "lessonId", "B"), (units[2], "unitId", "U"),
                                (units[1], "legacyIds", units[1]["legacyIds"] * 2),
                                (units[1], "knowledge", ["?"]), (units[1], "level", "expert"),
                                (units[1], "prerequisites", dict(handoff=["V"])),
                                (self.graph["knowledge"], "K", ["K"]), (self.graph, "retired", ["B"])):
            prior = obj[key]
            obj[key] = value
            self.assertRaises(ValueError, D._mapping, self.graph)
            obj[key] = prior
        self.bind()
        self.ctx["facts"]["handoff"]["U"] = PROOF
        self.assertIsNone(self.choose("C2")["selection"])
        self.ctx["facts"]["segments"] = {"U:1": PROOF}
        self.assertEqual(self.choose("C2")["selection"]["parts"], lessons[2]["parts"])
        self.assertRaises(ValueError, self.choose, "U")
        self.assertRaises(ValueError, self.choose, "old")
        (self.repo.parent / "git" / "escape").symlink_to(self.repo)
        (self.repo / "existing").mkdir()
        (self.repo / "existing-file").write_bytes(b"occupied")
        (self.repo.parent / "git" / "source-file").write_bytes(b"occupied")
        for root in ("../l02", "/l02", "src/../../a", "second", ".git", "docs/course-v2/l02", "escape",
                     ".github", ".github/workflows", "existing-file", "source-file", "source-file/new",
                     "existing/new", "internal", "internal/runtime", "tools/learning-toolkit", "cmd",
                     "docs", "docs/acceptance/L01", "scripts", "scripts/course_render", "STATUS.md"):
            self.auth["resources"]["B"] = root
            self.assertRaisesRegex(ValueError, "S1", self.choose, "B")
        for root in ("src", "native/l02"):
            self.auth["resources"]["B"] = root
            self.assertEqual(self.choose("B")["selection"]["resourceRoot"], root)

    def snapshot(self):
        for name in [M.PLAN, M.ROADMAP, "STATUS.md", D.GATE, D.HANDOFF, D.COURSE + "/knowledge-map.json"]:
            path = self.repo / name
            path.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(ROOT / name, path)
        shutil.copytree(ROOT / "internal", self.repo / "internal")
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        # Import exactly the original commit and the reachable internal/ scope.
        tree = D._run(ROOT, "git", "rev-parse", SHA + "^{tree}")
        entries = D._run(ROOT, "git", "ls-tree", "-rt", SHA, "--", "internal").splitlines()
        ids = SHA.encode() + b"\n" + tree + b"".join(e.split()[2] + b"\n" for e in entries)
        pack = subprocess.check_output(["git", "pack-objects", "--stdout"], cwd=ROOT, input=ids)
        subprocess.check_output(["git", "index-pack", "--stdin"], input=pack, cwd=self.repo)

        # The temporary main commit is distinct from the R0 source commit.
        D._run(self.repo, "git", "add", "--", "docs", "internal", "STATUS.md")
        D._run(self.repo, "git", "-c", "user.name=Fixture", "-c", "user.email=test@example.invalid",
               "commit", "-qm", "Synthetic main [skip ci]")
        self.auth["main"] = self.ctx["main"] = D._run(self.repo, "git", "rev-parse", "HEAD").decode().strip()

    def test_mar_main_commit(self):
        self.snapshot()
        self.ctx["graph"] = self.graph = M.projection(self.repo)
        self.auth.update(courseId=D.REPO, resources={"L01": "src"}, lessons=["L01"])
        self.bind()
        self.assertEqual(self.choose()["selection"]["main"], self.auth["main"])
        tree = D._run(self.repo, "git", "rev-parse", "HEAD^{tree}").decode().strip()
        for forged in (SHA, tree, "d" * 40, SHA[:12]):
            self.auth["main"] = self.ctx["main"] = forged
            self.assertRaisesRegex(ValueError, "S1", self.choose)

    def test_mar_review_requires_commit(self):
        self.snapshot()
        self.ctx["graph"] = self.graph = M.projection(self.repo)
        self.auth.update(courseId=D.REPO, resources={"L06": "src"}, lessons=["L06"])
        self.bind()
        self.ctx["facts"] = dict(handoff={"U-R0": PROOF}, knowledge={"K0": PROOF, "K1": PROOF})
        approval = hashlib.sha256((self.repo / M.PLAN).read_bytes()).hexdigest()
        commit = self.auth["main"]
        tree = D._run(self.repo, "git", "rev-parse", "HEAD^{tree}").decode().strip()
        for sha in (commit, tree):
            self.auth["baseline"] = sha
            record = dict(sourceSha=sha, kind="review", approval=approval, units=["U-L06"], original=M.PLAN)
            self.ctx["engineering"]["R0"] = record
            self.auth["approvals"] = {"R0": D._digest(record)}
            for lesson in ("L06", "next"):
                result = self.choose(lesson)
                if sha == commit:
                    self.assertEqual(result["selection"]["sourceSha"], commit)
                else:
                    self.assertIsNone(result["selection"])
                    self.assertIn("engineering", result["qualifications"]["content"]["missing"])

    def test_projection(self):
        self.snapshot()
        for electives, size in ((True, (19, 30)), (False, (18, 29))):
            graph = M.projection(self.repo, electives=electives)
            D._mapping(graph)
            edges = graph["knowledge"]
            self.assertEqual((len(edges), sum(map(len, edges.values()))), size)
            route = [u for u in graph["units"] if u["level"] == "base"]
            self.assertEqual(list(dict.fromkeys(u["stageId"] for u in route)), list(M.STATIONS))
            self.assertEqual(route[-1]["first"], ["K17"])
            mastered, completed = set(), set()
            for u in route:
                self.assertLessEqual(set(u["prerequisites"]["knowledge"]), mastered, u["unitId"])
                self.assertLessEqual(set(u["prerequisites"]["handoff"]), completed)
                completed.add(u["unitId"])
                for k in u["mastery"]:
                    self.assertLessEqual(set(edges[k]), mastered, k)
                    self.assertEqual(graph["topics"][k]["mastery"], u["stageId"])
                    mastered.add(k)
                if u["stageId"] != "R0":
                    self.assertIsNone(D._r0(self.repo, SHA, [u]))
                original = u.pop("evidence")
                self.assertRaises(ValueError, D._mar_graph, self.repo, graph)
                u["evidence"] = original
            self.assertEqual(mastered, {f"K{i}" for i in range(18)})
            route[-1]["prerequisites"]["handoff"] = ["O-velora"]
            self.assertRaises(ValueError, D._mapping, graph)
        original = (self.repo / M.ROADMAP).read_text()
        for term in ("审批绑定", "有界并行", "只读脱敏观测", "重规划与停止", "真实闭环与", "和组合故障"):
            (self.repo / M.ROADMAP).write_text(original.replace(term, ""))
            self.assertRaises(M.MapError, M.projection, self.repo)

        roadmap = self.repo / M.ROADMAP
        roadmap.write_text(original.replace("R7 的 K14", "R7 和 Velora 必修的 K14"))
        self.assertRaises(M.MapError, M.projection, self.repo)
        roadmap.write_text(original)
        plan = self.repo / M.PLAN
        lines = plan.read_text().splitlines(keepends=True)
        for prefix in ("| Multi-Agent |", "| L02 |"):
            plan.write_text("".join(line for line in lines if not line.startswith(prefix)))
            self.assertRaises(M.MapError, M.projection, self.repo)

    def test_mar_split_and_merge(self):
        self.snapshot()
        self.ctx["graph"] = self.graph = M.projection(self.repo)
        u = self.graph["units"][1]
        u["segments"] = u["legacyIds"][0]["last"] = 2
        self.graph["lessons"][1:3] = [
            dict(lessonId="A", version="1", parts=[["U-L02", 1]], capacity=1),
            dict(lessonId="B", version="1", parts=[["U-L02", 2], ["U-L03", 1]], capacity=2)]
        self.auth.update(courseId=D.REPO, resources={"A": "src", "B": "second"}, lessons=["A", "B"])
        self.ctx["facts"] = dict(knowledge={"K0": PROOF}, handoff={"U-L01": PROOF})
        self.assertRaises(ValueError, self.choose)
        self.bind()
        self.assertEqual(D.legacy_lookup(self.graph, "v2", "L02"), [("A", "U-L02", 1), ("B", "U-L02", 2)])
        self.assertEqual(self.choose()["selection"]["lessonId"], "A")
        self.assertIsNone(self.choose("B")["selection"])
        self.ctx["facts"]["segments"] = {"U-L02:1": PROOF}
        self.assertIsNone(self.choose("B")["selection"])
        self.ctx["facts"]["handoff"]["U-L02"] = PROOF
        self.assertEqual(self.choose("B")["selection"]["lessonId"], "B")
        u["legacyIds"][0]["last"] = 1
        self.bind()
        self.assertRaises(ValueError, self.choose)

    def test_legacy_blocks_but_v3_skips(self):
        self.snapshot()
        self.assertEqual(D._source("L02"), "docs/course-v2/l02-candidate/content.md")
        self.graph["stages"] = ["G", "R1a", "R0"]
        self.graph["knowledge"]["K1"] = []
        for unit, stage in zip(self.graph["units"][1:], ("R1a", "R0")):
            unit.update(kind="implementation", stageId=stage, knowledge=["K1"],
                        prerequisites={}, scenarioIds=["R0-X01A"])
        self.bind()
        for manifest in ({}, {"Start": {}}):
            old = dict(units={name: dict(stages=[stage], knowledge=["K1"], prerequisites=[])
                              for name, stage in [("B", "R1a"), ("C2", "R0")]},
                       published=manifest, accepted={"R0": SHA},
                       indexed_topics={"K1": dict(implemented=[], acceptedEvidence=[])})
            self.assertEqual(M.select_next(old)["status"], "blocked")
            self.ctx["facts"]["publish"] = {key: PROOF for key in manifest}
            self.assertIsNone(self.choose("B")["selection"])
            self.assertEqual(self.choose(), self.choose("C2"))
            self.assertEqual(self.choose()["selection"]["lessonId"], "C2")

    def test_mar(self):
        self.snapshot()
        self.ctx["graph"] = self.graph = M.projection(self.repo)
        self.auth.update(courseId=D.REPO, resources={"Lab-R0": "src"}, lessons=["Lab-R0"])
        self.bind()
        self.ctx["facts"] = dict(handoff={"U-L05": PROOF}, knowledge={"K0": PROOF, "K1": PROOF})
        self.assertEqual(self.choose()["selection"]["lessonId"], "Lab-R0")
        self.auth.update(courseId=D.REPO, resources={"L02": "src"}, lessons=["L02"])
        self.bind()
        for published in ({}, {"U-L01": PROOF}):
            self.ctx["facts"] = dict(publish=published, knowledge={"K0": PROOF})
            for request in ("next", "L02"):
                self.assertIsNone(self.choose(request)["selection"])
            self.ctx["facts"]["handoff"] = {"U-L01": PROOF}
            for request in ("next", "L02"):
                result = self.choose(request)
                fixed = result["selection"]
                self.assertEqual(D._source("L02", selection=fixed), "src/content.md")
                self.assertEqual(fixed["sourceSha"], SHA)
                self.assertEqual("publish:U-L01" in result["qualifications"]["publish"]["missing"], not published)
        self.auth["baseline"] = "c" * 40
        self.assertIsNone(self.choose()["selection"])
        self.auth["baseline"] = SHA
        for name, token in (("STATUS.md", "Accepted"), (D.HANDOFF, SHA), (D.GATE, SHA),
                            ("internal/runtime/driver.go", "package")):
            path = self.repo / name
            text = path.read_text()
            path.write_text(text.replace(token, "invalid"))
            self.assertIsNone(self.choose()["selection"])
            path.write_text(text)


if __name__ == "__main__":
    unittest.main()
