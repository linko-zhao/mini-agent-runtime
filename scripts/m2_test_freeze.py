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


def fixture(parent, *, lesson="B", resource="src", enhanced=False, measured=False):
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
    case = dict(id="R0-X01A", mode="推演", input="输入甲", prediction="预测一次", steps="先读",
                counts="计数一", snapshot="状态乙", feedback="反馈成功", answer="答案为一")
    if measured:
        case.update(mode="实测", observation="docs/architecture/synthetic.json")
        _save(main, case["observation"], io.encode(dict(
            sourceSha=source, kind="driver-observation", scenario=case)))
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
    teaching = dict(goal="学会计数", conditions="输入甲", steps="先读", state="状态乙",
                    result="反馈成功", conclusion="只读一次", answer="答案为一", limits="仅限样例")
    draft = """# 如何计数
学会计数。仅限样例。

## 推演任务
R0-X01A 推演，输入甲，预测一次。先读[数据](data.txt)，计数一，状态乙，反馈成功。

## 结论
只读一次。答案为一。
"""
    if measured:
        draft = draft.replace("推演", "实测")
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

    def _resource(self, name, raw):
        _save(self.args["repo"]/"src", name, raw)
        self.args["research"]["resources"][name] = dict(origin="local v1", sha256=io.sha(raw))

    def test_nested_records(self):
        self.body.write_text(self.body.read_text()+"\n[轨迹](trace.json)\n")
        for container in ([{"runId": "a", "agentId": "b", "taskId": "c"}],
                          {"series": [1, {"nested": [{"approval": True}]}]}):
            self._resource("trace.json", io.encode(container))
            self.rejected("S3")
        self.assertFalse(_git(self.repo, "for-each-ref", "refs/m2"))

    def test_svg_references(self):
        self.body.write_text(self.body.read_text()+"\n![图](img.svg)\n")
        self.args["research"].setdefault("figures", {})["img.svg"] = "只读一次"
        for body in ('<image href="https&#58;&#47;&#47;example.com/1"/>',
                     '<image href="missing.png"/>', '<use href="#missing"/>',
                     '<g xmlns:x="http://www.w3.org/1999/xlink" x:href="//outside/img"/>',
                     '<script/>', '<animate attributeName="href"/>',
                     '<g style="fill:u&#114;l(https://outside)"/>', '<g onload="foo()"/>'):
            with self.subTest(body=body):
                self._resource("img.svg", f"<svg>{body}</svg>".encode())
                self.rejected("S3")
        self._resource("img.svg", b'<!DOCTYPE svg><svg/>')
        self.rejected("S3")
        self._resource("img.svg", b'<svg><g id="x"/><use href="#x"/></svg>')
        self.assertEqual(len(D.candidate_files(**self.args)["files"]), 3)

    def test_data_floats_and_text_fence(self):
        parent = self.parent/"enhanced"
        parent.mkdir()
        self.args = fixture(parent, enhanced=True)
        body = self.args["repo"]/"src/content.md"
        body.write_text(body.read_text()+"\n```text\n计数 = 1\n```\n")
        for raw in (b"[1e999]", b"[NaN]", b"[Infinity]", b'[{"agentId":"a"}]'):
            self._resource("data.txt", raw)
            self.rejected("S3")
        self._resource("data.txt", b"[1.5]")
        self.assertEqual(len(D.candidate_files(**self.args)["files"]), 4)

    def test_each_mermaid_needs_its_own_conclusion(self):
        draft = self.body.read_text()
        figures = self.args["research"].setdefault("figures", {})
        if "mermaid" not in figures:
            draft += "\n```mermaid\nflowchart LR\nA --> B\n```\n\n请求只读一次。\n"
            figures["mermaid"] = "请求只读一次"
        self.body.write_text(draft+"\n```mermaid\nflowchart LR\nP --> Q\n```\n\n流程止于 Q。\n")
        self.rejected("S3")
        figures["mermaid"] = ["请求只读一次", "流程止于 Q"]
        self.assertTrue(D.candidate_files(**self.args)["evidence"]["mermaid"])

    def test_retry_after_ref_publication(self):
        first = D.candidate_files(**self.args)
        ref = "refs/m2/" + first["origin"]["recordCommit"]
        state = io.tree(self.repo)
        stamps = {path: path.stat().st_mtime_ns for path in (self.repo/".git").rglob("*")}
        self.assertEqual(D.candidate_files(**self.args), first)
        self.assertEqual(state, io.tree(self.repo))
        self.assertEqual({p: p.stat().st_mtime_ns for p in stamps}, stamps)
        base = first["origin"]["baseCommit"]
        _git(self.repo, "update-ref", ref, base)
        self.rejected("S3")
        self.assertEqual(_git(self.repo, "rev-parse", ref).decode().strip(), base)

    def test_source_precedes_missing_copy(self):
        frozen = D.candidate_files(**self.args)
        changed = copy.deepcopy(self.args["research"])
        changed["citations"][0]["attachment"] = "missing.go"
        self.rejected("S3", research=changed)
        self.rejected("S3", frozen=frozen, research=changed)
        raw = b"[2]"
        (self.src/"data.txt").write_bytes(raw)
        self.args["research"]["resources"]["data.txt"]["sha256"] = io.sha(raw)
        self.rejected("S3", frozen=frozen)
        (self.src/"data.txt").unlink()
        self.args["research"]["resources"]["data.txt"]["origin"] = "revised"
        self.rejected("S2", frozen=frozen)

    def test_exact_scenario_and_visible_measurement_claims(self):
        draft = self.body.read_text()
        for old, new in (("R0-X01A", "R0-X01AB"), ("R0-X01A", "other-R0-X01A"),
                         ("R0-X01A 推演", "R0-X01A 非实测"), ("如何计数", "Driver 实测结果"),
                         ("如何计数", "Driver **实测**结果"), ("结论", "实测结果")):
            self.body.write_text(draft.replace(old, new))
            with self.subTest(new=new):
                self.rejected("S2")
        self.body.write_text(draft+"\n本例为推演，非实测。\n")
        result = D.candidate_files(**self.args)
        self.assertEqual(result["evidence"]["proof"]["scenarios"][0]["mode"], "推演")

    def test_each_scenario_has_its_own_label(self):
        cases = [{"id": "R0-X01A", "mode": "实测"}, {"id": "R0-X01B", "mode": "推演"}]
        D._scenario_markers(cases, ["R0-X01A 实测，R0-X01B 推演"])
        for lines in (["R0-X01A 推演，R0-X01B 实测"], ["R0-X01A 实测，R0-X01B"],
                      ["R0-X01A 非实测，R0-X01B 推演"]):
            with self.assertRaises(ValueError):
                D._scenario_markers(cases, lines)

    def test_record_disguised_as_text(self):
        record = b'[{"runId":"a","agentId":"b","taskId":"c"}]'
        for prefix in (b"", b"\xef\xbb\xbf \n"):
            self._resource("data.txt", prefix + record)
            self.rejected("S3")
        self.assertFalse(_git(self.repo, "for-each-ref", "refs/m2"))
        for raw in (b'\xef\xbb\xbf[{"value":1.5}]', b'ordinary text', record + b'.map(x => x.runId)'):
            with self.subTest(raw=raw):
                self._resource("data.txt", raw)
                self.assertEqual(len(D.candidate_files(**self.args)["files"]), 2)

    def test_multi_id_measurement_heading(self):
        draft = self.body.read_text()
        for second in ("R0-X01A", "R0-X01B"):
            if second == "R0-X01B":
                self.args["selection"]["scenarioIds"].append(second)
                self.args["current"]["selection"] = copy.deepcopy(self.args["selection"])
                cases = self.args["research"]["scenarios"]
                cases.append({**cases[0], "id": second})
                draft += "\nR0-X01B 推演。\n"
            heading = f"Driver 实测结果：R0-X01A 与 {second}"
            self.body.write_text(draft.replace("如何计数", heading))
            with self.subTest(heading=heading):
                self.rejected("S2")
        self.assertFalse(_git(self.repo, "for-each-ref", "refs/m2"))

    def test_reserved_image_name_even_when_linked_for_download(self):
        self._resource("mermaid", b"diagram")
        self.args["research"]["figures"] = {"mermaid": "只读一次"}
        self.body.write_text(self.body.read_text()+"\n![图](./mermaid) [下载](mermaid)\n")
        with self.assertRaisesRegex(ValueError, "^S3: reserved image name: mermaid"):
            D.candidate_files(**self.args)
        self.assertFalse(_git(self.repo, "for-each-ref", "refs/m2"))

    def test_markdown_management_records(self):
        draft = self.body.read_text()
        record = '{"runId":"x","agentId":"y","taskId":"z","approval":true}'
        nested = '\ufeff[\n  {"record": ' + record + '}\n]'
        before = io.tree(self.repo)
        for block in (record, nested, "前文\n"+record+"\n后文", "`"+record+"`",
                      "```text\n"+nested+"\n```", "```json\n"+record+"\n```",
                      "```text\n日志\n\ufeff"+record+"\n结束\n```"):
            self.body.write_text(draft+"\n"+block+"\n")
            with self.subTest(block=block), self.assertRaisesRegex(ValueError, "^S3: management metadata"):
                D.candidate_files(**self.args)
        self.body.write_text(draft)
        self.assertEqual(before, io.tree(self.repo))
        self.body.write_text(draft+'\n说明 runId、agentId、taskId 的含义。\n'
                             '\n```text\nconst sample = {"runId":"x"};\n[{"reading":1.5}]\n```\n')
        self.assertEqual(len(D.candidate_files(**self.args)["files"]), 2)

    def test_multiline_records_between_explanations(self):
        draft = self.body.read_text()
        record = '{\n "runId":"x",\n "agentId":"y",\n "taskId":"z",\n "approval":true\n}'
        log = "日志\n"+record+"\n结束"
        before = io.tree(self.repo)
        for block in (log, "```text\n"+log+"\n```",
                      "前文\n[1.5]\n\ufeff[\n"+record+"\n]\n后文"):
            self.body.write_text(draft+"\n"+block+"\n")
            with self.subTest(block=block), self.assertRaisesRegex(ValueError, "^S3: management metadata"):
                D.candidate_files(**self.args)
        self.body.write_text(draft)
        self.assertEqual(before, io.tree(self.repo))
        example = "日志\n{\n \"reading\":1.5\n}\n结束\n[" + record + "].map(x => x.runId)"
        self.body.write_text(draft+"\n```text\n"+example+"\n```\n")
        self.assertEqual(len(D.candidate_files(**self.args)["files"]), 2)

    def test_records_across_paragraphs_and_in_inline_code(self):
        draft = self.body.read_text()
        record = '{"runId":"x","taskId":"z","approval":true}'
        multiline = '{\n "runId":"x",\n\n "taskId":"z",\n "approval":true\n}'
        before = io.tree(self.repo)
        for block in ("日志："+record+"。结束", "// 审批日志 "+record,
                      "日志 [1.5] 记录 "+multiline+" 结束", "日志\n"+multiline+"\n结束", "日志\n`"+record+"`\n结束",
                      "前文 `[1.5]`，再看 ``"+record+"``。", "日志\n**"+record+"**\n结束"):
            self.body.write_text(draft+"\n"+block+"\n")
            with self.subTest(block=block), self.assertRaisesRegex(ValueError, "^S3: management metadata"):
                D.candidate_files(**self.args)
        self.body.write_text(draft)
        self.assertEqual(before, io.tree(self.repo))
        self.body.write_text(draft+'\n说明 `runId`、`const x = '+record+';` 和 `{"reading":1.5}`。\n')
        self.assertEqual(len(D.candidate_files(**self.args)["files"]), 2)

    def test_visible_record_stream_and_log_assignment(self):
        draft = self.body.read_text()
        record = '{"runId":"x","agentId":"y","taskId":"z","approval":true}'
        before = io.tree(self.repo)
        for block in ("> "+record.replace(",", ",\n> \n> "),
                      "2026-12-31 12:00:00 INFO 审批记录="+record+"。",
                      "日志("+record+")", "`审批记录="+record+"`",
                      '> {**"runId"**:"x",\n> `"taskId"`:"z",  \n> "approval":true}',
                      "```text\nINFO 审批记录="+record+"\n```"):
            self.body.write_text(draft+"\n\n"+block+"\n")
            with self.subTest(block=block), self.assertRaisesRegex(ValueError, "^S3: management metadata"):
                D.candidate_files(**self.args)
        self.body.write_text(draft)
        self.assertEqual(before, io.tree(self.repo))
        self.body.write_text(draft+'\n示例：`const row = '+record+';`。\n')
        self.assertEqual(len(D.candidate_files(**self.args)["files"]), 2)

    def test_multiple_records_in_text_attachment(self):
        record = b'{"runId":"A","agentId":"Y","taskId":"Z","approval":true}'
        before = io.tree(self.repo/".git")
        for raw in (record+b"\n"+record.replace(b'"A"', b'"B"'),
                    b'\xef\xbb\xbf{"reading":1.5}\r\n'+record+b"\r\n",
                    b"INFO status=ok\nINFO approval="+record+b"\nend",
                    b'\xef\xbb\xbfINFO {"events":[\n'+record+b'\n]}\n'):
            self._resource("data.txt", raw)
            with self.subTest(raw=raw), self.assertRaisesRegex(ValueError, "^S3: management metadata"):
                D.candidate_files(**self.args)
        self.assertEqual(before, io.tree(self.repo/".git"))
        for raw in (b'{"reading":1.5}\n{"reading":2.5}', b'const sample = '+record+b';'):
            self._resource("data.txt", raw)
            with self.subTest(raw=raw):
                self.assertEqual(len(D.candidate_files(**self.args)["files"]), 2)

    def test_visible_image_alternative(self):
        draft = self.body.read_text()
        self._resource("fig.svg", b"<svg><text>1</text></svg>")
        self.args["research"].setdefault("figures", {})["fig.svg"] = "只读一次"
        for alt in ("&nbsp;", "&#160; &#xA0;", "**&nbsp;**"):
            with self.subTest(alt=alt):
                self.body.write_text(draft+f"\n![{alt}](fig.svg)\n")
                with self.assertRaisesRegex(ValueError, "^S3: missing or unsafe alternative text"):
                    D.candidate_files(**self.args)
        self.body.write_text(draft+'\n![{&quot;runId&quot;:&quot;x&quot;}](fig.svg)\n')
        with self.assertRaisesRegex(ValueError, "^S3: management metadata"):
            D.candidate_files(**self.args)
        self.assertFalse(_git(self.repo, "for-each-ref", "refs/m2"))
        self.body.write_text(draft+'\n![**只读一次**，*到达* `乙`](fig.svg)\n')
        self.assertEqual(len(D.candidate_files(**self.args)["files"]), 3)

    def test_diagram_and_title_cannot_claim_measurement(self):
        draft = self.body.read_text()
        research = self.args["research"]
        graph = "\n```mermaid\nflowchart LR\n A[R0-X01A 实测] --> B[读取]\n```\n\n读取一次。\n"
        self.body.write_text(draft.replace("(data.txt)", '(data.txt "R0-X01A 实测")'))
        self.rejected("S2")
        research["figures"] = {"mermaid": "读取一次"}
        self.body.write_text(draft+graph)
        self.rejected("S2")
        self.assertFalse(_git(self.repo, "for-each-ref", "refs/m2"))
        plain = draft.replace("(data.txt)", '(data.txt "R0-X01A 推演")')
        self.body.write_text(plain+graph.replace("实测", "推演"))
        self.assertTrue(D.candidate_files(**self.args)["evidence"]["mermaid"])

    def test_svg_visible_and_accessible_claims(self):
        draft = self.body.read_text()
        self.args["research"]["figures"] = {"fig.svg": "只读一次"}
        self.body.write_text(draft+"\n![状态](fig.svg)\n")
        for fragment in ("<title>R0-X01A 实测</title>", "<text>R0-X01A 实<tspan>测</tspan></text>",
                         '<g aria-label="R0-X01A 实测"/>', '<desc>R0-X01A 实&#27979;</desc>',
                         '<g aria-labelledby="s"/><g id="s">R0-X01A 实测</g>'):
            self._resource("fig.svg", f"<svg>{fragment}</svg>".encode())
            with self.subTest(fragment=fragment):
                self.rejected("S2")
        self._resource("fig.svg", b'<svg><text>{&quot;runId&quot;:<tspan>1}</tspan></text></svg>')
        self.rejected("S3")
        self._resource("fig.svg", b'<svg aria-labelledby="missing"/>')
        self.rejected("S3")
        valid = '<svg aria-labelledby="s"><text id="s">R0-X01A <tspan>推演</tspan></text></svg>'
        self._resource("fig.svg", valid.encode())
        self.body.write_text(draft+'\n![状态](fig.svg "R0-X01A 实测")\n')
        self.rejected("S2")
        self.assertFalse(_git(self.repo, "for-each-ref", "refs/m2"))
        self.body.write_text(draft+'\n![状态](fig.svg "R0-X01A 推演")\n')
        self.assertEqual(len(D.candidate_files(**self.args)["files"]), 3)

    def test_illustration_cannot_borrow_another_scenarios_evidence(self):
        cases = [dict(id="R0-X01A", mode="推演"), dict(id="R0-X01B", mode="实测")]
        markers = ["R0-X01A 推演", "R0-X01B 实测"]
        D._scenario_markers(cases, markers + ["A[R0-X01A 推演] --> B[R0-X01B 实测]"])
        for extra in ("R0-X01A 与 R0-X01B 实测", "R0-X01B 推演", "A[R0-X01A 实测] --> B[读取]"):
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                D._scenario_markers(cases, markers+[extra])

    def test_svg_only_in_enhancement_still_validated(self):
        parent = self.parent/"enhanced"
        parent.mkdir()
        self.args = fixture(parent, enhanced=True)
        config = self.args["research"]["enhancement"]["config"]
        config["workbench"][0]["style"] = "extra.svg"
        _save(self.args["repo"]/"src", "render.json", io.encode(config))
        self._resource("extra.svg", b'<svg><image href="missing.png"/></svg>')
        with self.assertRaisesRegex(ValueError, "^S3: SVG reference"):
            D.candidate_files(**self.args)

    def test_node_label_after_scenario_id_must_match_observation(self):
        parent = self.parent/"observed"
        parent.mkdir()
        for measured, args in ((False, self.args), (True, fixture(parent, measured=True))):
            good, bad = ("实测", "推演") if measured else ("推演", "实测")
            args["research"]["figures"] = {"mermaid": "读取一次"}
            body = args["repo"]/"src/content.md"
            draft = body.read_text()
            graph = "\n```mermaid\nflowchart LR\n A[R0-X01A {}] --> B[读取]\n```\n\n读取一次。\n"
            for label in (bad, f"（{bad}）", f"({bad})"):
                body.write_text(draft+graph.format(label))
                with self.subTest(mode=good, label=label), self.assertRaisesRegex(ValueError, "^S2:"):
                    D.candidate_files(**args)
            self.assertFalse(_git(args["repo"], "for-each-ref", "refs/m2"))
            body.write_text(draft+graph.format(f"（{good}）"))
            result = D.candidate_files(**args)
            self.assertEqual(result["evidence"]["proof"]["scenarios"][0]["mode"], good)

    def test_title_cannot_supply_the_body_scenario_label(self):
        draft = self.body.read_text().replace("推演任务", "任务").replace(
            "(data.txt)", '(data.txt "R0-X01A 推演")')
        for replacement in ("", "R0-X01A\n\n推演，"):
            self.body.write_text(draft.replace("R0-X01A 推演，", replacement))
            with self.subTest(replacement=replacement), self.assertRaisesRegex(
                    ValueError, "^S2: missing Scenario ID or evidence label"):
                D.candidate_files(**self.args)
        self.assertFalse(_git(self.repo, "for-each-ref", "refs/m2"))
        self.body.write_text(draft)
        self.assertEqual(len(D.candidate_files(**self.args)["files"]), 2)
