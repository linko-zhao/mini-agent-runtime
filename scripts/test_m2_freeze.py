"""Synthetic five-root Git fixture. Only the historical comparison reads project objects."""
import copy
from pathlib import Path
import tempfile
import unittest

import course_domain as D
import toolkit_evidence_domain as historical
import toolkit_evidence_inputs as io
from course_freeze import _git


def _save(repo, name, data):
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _commit(repo):
    _git(repo, "add", ".")
    _git(repo, "-c", "user.name=Fixture", "-c", "user.email=test@invalid",
         "commit", "-m", "synthetic [skip ci]")
    return _git(repo, "rev-parse", "HEAD").decode().strip()


def fixture(parent, *, lesson="B", resource="src", enhanced=False):
    roots = {k: str(parent/k) for k in ("main", "git", "temp", "out", "log")}
    for path in roots.values():
        Path(path).mkdir()
    main, repo = parent/"main", parent/"git"
    _git(main, "init", "-q")
    module = ("go.mod", "cmd/main.go", "internal/example.go", "integration/test.go")
    for name in module:
        _save(main, name, b"module fixture\n" if name == "go.mod" else b"package fixture\n")
    source = _commit(main)
    _save(main, D.GATE, ("Gate A " + source).encode())
    handoff = dict(kind="implementation", scope=dict(paths=list(module)),
                   results=[dict(id="scenario", sha=source, exitCode=0)],
                   handoff=dict(commitSha=source, artifacts=[D.GATE]))
    _save(main, D.HANDOFF, io.encode(handoff))
    (main/D.COURSE).mkdir()
    base = _commit(main)
    _git(main, "clone", "--no-local", "-q", str(main), str(repo))
    auth = dict(contract="m2.v1", roots=roots, lessons=[lesson], baseline=source,
                main=base, resources={lesson: resource}, mappingDigest=io.digest("g1"),
                target="domain" if enhanced else "plain", mode="single", builder="toolkit",
                render="render.json" if enhanced else None)
    sel = dict(contract="m2.v1", lessonId=lesson, courseId="C", version="1", main=base,
               sourceSha=source, resourceRoot=resource, graphVersion="g1", mappingDigest=auth["mappingDigest"], scenarioIds=["R0-X01A"],
               authorizationDigest=io.digest(auth))
    current = dict(selection=copy.deepcopy(sel), qualifications=dict(content=dict(ok=True)))
    case = dict(id="R0-X01A", mode="推演", input="输入甲", prediction="预测一次", steps="先读",
                counts="计数一", snapshot="状态乙", feedback="反馈成功", answer="答案为一")
    teaching = dict(goal="学会计数", conditions="输入甲", steps="先读", state="状态乙",
                    result="反馈成功", conclusion="只读一次", answer="答案为一", limits="仅限样例")
    draft = """# 如何计数
学会计数。仅限样例。

## 推演任务
R0-X01A 推演，输入甲，预测一次。先读[数据](data.txt)，计数一，状态乙，反馈成功。

## 结论
只读一次。答案为一。
"""
    assets = {"data.txt": b"[1]\n"}
    research = dict(lessonId=lesson, main=base, sourceSha=source, scenarios=[case],
                    citations=[dict(path=module[2], sha=source, start=1, end=1, excerpt="package fixture\n")],
                    teaching=teaching)
    if enhanced:
        assets["work.js"] = b"function mount(container, data) { container.textContent=data[0] }"
        config = dict(workbench=[dict(resource="data.txt", script="work.js")],
                      collapse=[dict(section=["结论"])])
        research["enhancement"] = dict(config=config, purpose="演示读数", basis="设计 v1")
        _save(repo/resource, "render.json", io.encode(config))
    research["resources"] = {k: dict(origin="fixture v1", sha256=io.sha(v)) for k, v in assets.items()}
    _save(repo/resource, "content.md", draft.encode())
    for path, raw in assets.items():
        _save(repo/resource, path, raw)
    return dict(repo=repo, lesson=lesson, authorization=auth, selection=sel,
                current=current, research=research)


class Freeze(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.parent = Path(temp.name)
        self.args = fixture(self.parent)
        self.repo = self.args["repo"]
        self.src = self.repo / "src"
        self.body = self.src / "content.md"

    def test_archive_and_reconcile(self):
        before = io.local(self.parent/"main", [])
        receipt = D.candidate_files(**self.args)
        origin = receipt["origin"]
        files = io.extract(self.repo, origin["archiveCommit"], "src")
        self.assertEqual(files, io.inventory(self.src))
        self.assertEqual(receipt["files"], files)
        self.assertEqual(len(files), 2)
        self.assertEqual(origin["candidateId"], io.digest(dict(schema="candidate.v1", files=files)))
        self.assertEqual(before, io.local(self.parent/"main", []))
        state = io.tree(self.repo)
        self.assertEqual(D.candidate_files(**self.args, frozen=receipt), receipt)
        self.assertEqual(state, io.tree(self.repo))
        for key in ("manifestBlob", "inputDigest"):
            with self.assertRaisesRegex(ValueError, "S3"):
                D.candidate_files(**self.args, frozen={**receipt, key: "0"*len(receipt[key])})

    def test_historical(self):
        repo = Path(__file__).resolve().parents[1]
        origin, files, _ = historical.archive(repo, None)
        self.assertEqual(origin["candidateId"], historical.CANDIDATE)
        self.assertEqual(io.digest(dict(schema="candidate.v1", files=files)),
                         "114d73c3d9d3dd1758e328127ab2390f34e45ebc5606af14c1bd3949ba5657eb")

    def rejected(self, stage, **extra):
        with self.assertRaisesRegex(ValueError, "^" + stage):
            D.candidate_files(**{**self.args, **extra})

    def test_authorization_and_fixed_selection(self):
        for key, value in (("lessonId", "L02"), ("resourceRoot", "docs/course-v2/l01-candidate"),
                           ("graphVersion", "g2"), ("authorizationDigest", "0"*64)):
            self.rejected("S1", selection={**self.args["selection"], key: value})
        self.rejected("S1", lesson="next")
        current = copy.deepcopy(self.args["current"])
        current["qualifications"]["content"]["ok"] = False
        self.rejected("S1", current=current)
        self.rejected("S1", repo=self.parent/"main")
        (self.parent/"temp").rmdir()
        (self.parent/"temp").symlink_to(self.repo)
        self.rejected("S1")
        self.assertFalse(_git(self.repo, "for-each-ref", "refs/m2"))

    def test_native_old_number_and_unselected_configuration(self):
        folder = self.parent/"other"
        folder.mkdir()
        legacy_id = fixture(folder, lesson="L02", resource="native/l02")
        result = D.candidate_files(**legacy_id)
        self.assertEqual(result["origin"]["lessonId"], "L02")
        self.rejected("S1", selection=legacy_id["selection"])
        _save(self.src, "render.json", b"{}")
        self.rejected("S3")

    def test_wrong_version_and_incomplete_module(self):
        research = self.args["research"]
        for key, value in (("sha", research["main"]), ("start", 0), ("end", 2), ("excerpt", "bogus")):
            self.rejected("S2", research={**research, "citations": [{**research["citations"][0], key: value}]})
        for name in (D.GATE, D.HANDOFF, "cmd/main.go", "integration/test.go", "go.mod"):
            path = self.repo/name
            raw = path.read_bytes()
            path.unlink()
            self.rejected("S2")
            path.write_bytes(raw)
        research["scenarios"][0]["mode"] = "实测"
        self.rejected("S2")

    def test_scenario_trace(self):
        scenario = self.args["research"]["scenarios"][0]
        for key in tuple(scenario):
            value = scenario.pop(key)
            with self.subTest(key=key):
                self.rejected("S2")
            scenario[key] = value
        self.body.write_text(self.body.read_text() + "\nDriver 实测。")
        self.rejected("S2")

    def test_content_contract(self):
        draft = self.body.read_text()
        for old, new in (("# 如何", "## 如何"), ("## 推演", "# 推演"), ("## 推演", "### 推演"),
                         ("学会计数。仅限样例。", ""), ("答案为一", "点击查看"),
                         ("data.txt", "../data.txt"), ("data.txt", "https://example.com/data"),
                         ("[数据]", ""), ("[数据]", "![ ]"), ("[数据]", "![图]"),
                         ("[数据](data.txt)", "<script src='//example.com'></script>[数据](data.txt)")):
            self.body.write_text(draft.replace(old, new))
            with self.subTest(old=old, new=new):
                self.rejected("S3")
        self.body.write_bytes(b"\xff")
        self.rejected("S3")

    def test_linked_record_hidden_file_missing_and_alias(self):
        self.body.write_text(self.body.read_text() + "\n[记录](run.json)")
        _save(self.src, "run.json", b"{}")
        self.args["research"]["resources"]["run.json"] = dict(origin="log", sha256=io.sha(b"{}"))
        self.rejected("S3")
        self.body.write_text(self.body.read_text().split("[记录]")[0])
        (self.src/"run.json").unlink()
        del self.args["research"]["resources"]["run.json"]
        path = self.src/"data.txt"
        path.rename(self.src/".hidden")
        self.rejected("S3")
        path.symlink_to(".hidden")
        self.rejected("S3")
        path.unlink()
        path.write_bytes(b"[1]\n")
        self.rejected("S3")
        (self.src/".hidden").unlink()
        path.write_bytes(b"[2]\n")
        self.rejected("S3")

    def test_optional_link_and_restart(self):
        url = "https://example.com/check"
        self.args["research"]["optionalLinks"] = [url]
        self.body.write_text(self.body.read_text() + f"\n[可选查证]({url})")
        receipt = D.candidate_files(**self.args)
        self.assertEqual(len(receipt["files"]), 2)
        for key in ("archiveCommit", "recordCommit", "baseCommit"):
            changed = copy.deepcopy(receipt)
            changed["origin"][key] = "1"*40
            self.rejected("S3", frozen=changed)
        self.body.write_text(self.body.read_text().replace("[可选", "![可选"))
        self.rejected("S3", frozen=receipt)

    def test_enhancement_and_static_copy(self):
        parent = self.parent/"other"
        parent.mkdir()
        self.args = fixture(parent, enhanced=True)
        root = self.args["repo"]/"src"
        self.assertEqual((root/"content.md").read_bytes(), self.body.read_bytes())
        receipt = D.candidate_files(**self.args)
        self.assertEqual(len(receipt["files"]), 4)
        config = root/"render.json"
        raw = config.read_bytes()
        config.write_bytes(raw+b"\n")
        self.rejected("S3", frozen=receipt)
        config.write_bytes(raw)
        script = root/"work.js"
        script.write_bytes(script.read_bytes()+b"\nfetch('/data')")
        self.rejected("S3")
        design = self.args["research"]["enhancement"]["config"]
        design["workbench"][0]["resource"] = "other.json"
        config.write_bytes(io.encode(design))
        self.rejected("S3")

    def test_single_file_optional_source_and_figure(self):
        research = self.args["research"]
        (self.src/"data.txt").unlink()
        research["resources"].clear()
        plain = self.body.read_text().replace("[数据](data.txt)", "数据")
        self.body.write_text(plain)
        receipt = D.candidate_files(**self.args)
        self.assertEqual(len(receipt["files"]), 1)
        c = research["citations"][0]
        c["attachment"] = "snippet.go"
        url = f'{historical.REPOSITORY}/blob/{c["sha"]}/{c["path"]}#L1-L1'
        self.body.write_text(plain + f'\n[源码](snippet.go "{url}")\n\n![读到状态乙](fig.svg)\n')
        assets = {"snippet.go": c["excerpt"].encode(), "fig.svg": b'<svg><text>1</text></svg>'}
        for name, raw in assets.items():
            _save(self.src, name, raw)
            research["resources"][name] = dict(origin="v1", sha256=io.sha(raw))
        research["figures"] = {"fig.svg": "只读一次"}
        self.assertEqual(len(D.candidate_files(**self.args)["files"]), 3)
        self.body.write_text(self.body.read_text().replace("#L1-L1", "#L1-L9"))
        self.rejected("S2")

    def test_recovery_priority_and_git_alias(self):
        receipt = D.candidate_files(**self.args)
        (self.src/"data.txt").unlink()
        research = copy.deepcopy(self.args["research"])
        research["citations"][0]["end"] = 2
        self.rejected("S2", frozen=receipt, research=research)
        self.rejected("S3", frozen=receipt)
        _save(self.repo, ".git/objects/info/alternates", b"/unapproved\n")
        self.rejected("S1", frozen=receipt, research=research)
