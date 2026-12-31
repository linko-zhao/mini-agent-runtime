"""MAR adapter for one production run. All file names are repository relative."""

import hashlib
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from html.parser import HTMLParser
from importlib.util import module_from_spec, spec_from_file_location

from course_render.resources import load_json

REPO = "mini-agent-runtime"
COURSE = "docs/course-v2"
MAP = f"{COURSE}/course_map.py"
ENGINEERING = "docs/architecture/engineering"
HANDOFF = f"{ENGINEERING}/examples/r0-accepted.json"
GATE = "docs/architecture/stages/R0-Acceptance.md"
VENDOR = "scripts/course_render/vendor"
RUNTIME = ("cmd", "internal", "integration", "go.mod")
RECORDS = {"DESIGN.md", "REVIEW.md"}
PAGE = "C07 C08 offline width-320 width-390 wide breakpoints zoom-200 keyboard reduced-motion no-js"
CHECKS = {
    "preflight": "preflight", "research": "research", "design": "design", "author": "author",
    "teaching": "knowledge visible-flow experiment transfer",
    "technical": "fixed-source runtime scenario reproduction",
    "content-fix": "changes regression",
    "build": "C01 C02 C03 C04 C05 C06 mar-static",
    "functional": PAGE + " navigation scenario fidelity",
    "visual": PAGE + " layout readability states",
    "page-fix": "changes regression",
    "delivery": "scope chain gates protected",
    "release-check": "release protected",
}


def required_checks(role, lesson, target="preview"):
    if role not in CHECKS:
        raise ValueError(f"unknown role: {role}")
    return CHECKS[role].split()


def _run(repo, *args):
    result = subprocess.run(args, cwd=repo, capture_output=True,
                            env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "PYTHONDONTWRITEBYTECODE": "1"})
    if result.returncode:
        error = (result.stderr or result.stdout).decode(errors="replace").strip()
        raise ValueError(f"{' '.join(args)} exited {result.returncode}: {error}")
    return result.stdout


def _file(repo, name):
    path = repo / name
    if (not path.is_relative_to(repo) or path.resolve() != path or not path.is_file()
            or path.relative_to(repo).as_posix() != name):
        raise ValueError(f"unsafe or missing file: {name}")
    return path


def _source(lesson):
    if not re.fullmatch(r"L[0-9]{2,}", lesson):
        raise ValueError(f"invalid MAR unit: {lesson}")
    return f"{COURSE}/{lesson.lower()}-candidate/content.md"


def _selection(repo):
    def check(script, *args):
        return json.loads(_run(repo, sys.executable, "-B", script, *args))

    index = check(MAP, "check")
    unit = check(MAP, "next")
    if index["status"] != "ok" or index["next"] != unit or unit["status"] != "ready":
        raise ValueError(f"course_map is not ready: {unit}")
    if (unit["stage"] != "R0" or index["acceptedStages"].get("R0") != unit["sourceSha"]
            or not unit["knowledge"] or not unit["scenarioIds"]):
        raise ValueError("no matching accepted MAR handoff for this stage and knowledge scope")
    context = unit["context"]
    if not set(context["unitPrerequisites"]).issubset(index["publishedUnits"]):
        raise ValueError("unpublished prerequisite")
    _run(repo, sys.executable, "-B", "scripts/check-course-structure.py")
    handoff = load_json(_file(repo, HANDOFF))
    state = check(f"{ENGINEERING}/check_handoff.py", "check", HANDOFF)
    proof = handoff["handoff"]
    if (state["status"] != "ready" or state["blockers"] or handoff["kind"] != "implementation"
            or proof["commitSha"] != unit["sourceSha"] or GATE not in proof["artifacts"]
            or {item["source"] for item in context["evidence"]} != {GATE}
            or not set(context["sourcePaths"]).issubset(handoff["scope"]["paths"])):
        raise ValueError("R0 handoff and Gate A do not match selected scope")
    _file(repo, GATE)
    _run(repo, "git", "cat-file", "-e", unit["sourceSha"] + "^{commit}")
    return unit


def select(repo, lesson, authorization):
    result = dict(lessonId=None, eligible=False, reason="", source=None, baseline=None, prerequisites=[])
    try:
        unit = _selection(repo)
        name = unit["unit"]
        if lesson not in ("next", name) or name not in authorization["lessons"]:
            raise ValueError(f"next eligible unit is {name}, check order and authorization")
        if authorization["baseline"] != unit["sourceSha"]:
            raise ValueError("authorization baseline does not match accepted stage")
        result.update(lessonId=name, eligible=True, reason="ready", source=_source(name),
                      baseline=unit["sourceSha"], prerequisites=unit["context"]["unitPrerequisites"])
    except (ValueError, KeyError, TypeError, OSError) as error:
        result["reason"] = str(error)
    return result


def _check_blob(repo, commit, name):
    if _file(repo, name).read_bytes() != _run(repo, "git", "cat-file", "blob", f"{commit}:{name}"):
        raise ValueError(f"engineering original differs from {commit}: {name}")


def _scenario_markers(cases, lines, *, require_all=True):
    """Only body paragraphs can establish labels. Every visible claim must agree."""
    modes = {case["id"]: case["mode"] for case in cases}
    ids = "|".join(re.escape(key) for key in modes)
    marker = re.compile(r"(?<![A-Za-z0-9_-])(" + ids + r")(?![A-Za-z0-9_-])")
    labelled = set()
    for line in lines:
        line = re.sub(r"(?:非|未|不是|没有|并非|不属于)\s*(?:实测|推演)", "", line)
        pieces = marker.split(line)
        prefix = pieces[0]
        # A leading measurement claim applies to every ID it introduces, including repeats.
        if "实测" in prefix and any(modes[key] != "实测" for key in (pieces[1::2] or modes)):
            raise ValueError("unsubstantiated measurement")
        grouped = []
        for index in range(1, len(pieces), 2):
            key, scope = pieces[index:index+2]
            grouped.append(key)
            if index+2 < len(pieces) and scope.strip() in ("与", "和", "及", "、", "/"):
                continue
            # Diagram syntax before the ID must not hide the label immediately after it.
            direct = re.match(r"[\s：:（(【\[]*(实测|推演)", scope)
            if direct and any(modes[item] != direct[1] for item in grouped):
                raise ValueError(f"wrong Scenario label: {key}")
            if index == 1 and len(pieces) == 3:
                scope = prefix + scope
            for scenario in grouped:
                if "实测" in scope and modes[scenario] != "实测":
                    raise ValueError(f"false measurement: {scenario}")
                if re.match(r"[\s：:（(【]*推演", scope) and modes[scenario] != "推演":
                    raise ValueError(f"wrong Scenario label: {scenario}")
                if modes[scenario] in scope:
                    labelled.add(scenario)
            grouped.clear()
    if require_all and labelled != modes.keys():
        raise ValueError("missing Scenario ID or evidence label")


def _mar_sources(repo, selection, research, *, doc=None, data=None):
    """Account separately for accepted code, main's handoff and actual teaching claims."""
    import toolkit_evidence_inputs as io
    from toolkit_evidence_inputs import require
    from toolkit_evidence_domain import REPOSITORY

    main, source = selection["main"], selection["sourceSha"]
    require(research["main"] == main and research["sourceSha"] == source
            and research["lessonId"] == selection["lessonId"], "research version")
    if doc is not None:
        _scenario_markers(research["scenarios"], (text for _, text in doc["paragraphs"]))
        _scenario_markers(research["scenarios"], doc["display"], require_all=False)
        for case in research["scenarios"]:
            for field in ("input", "prediction", "steps", "counts",
                          "snapshot", "feedback", "answer"):
                require(case[field].strip() and case[field] in doc["text"], f"Scenario {field}")
            require(doc["text"].index(case["prediction"]) < doc["text"].index(case["answer"]),
                    "Scenario prediction")
        citations = research["citations"]
        require(all(block in [c["excerpt"] for c in citations] for block in doc["code"]),
                "unverified source fence")
        for path, url in doc["titles"] + [(None, url) for url in doc["urls"]]:
            if url.startswith(REPOSITORY + "/blob/"):
                require(any((path is None or c.get("attachment") == path) and
                            url == f"{REPOSITORY}/blob/{source}/{c['path']}#L{c['start']}-L{c['end']}"
                            for c in citations), "wrong source link")
        for c in citations:
            if "attachment" in c:
                require(data[c["attachment"]] == c["excerpt"].encode(), "wrong local excerpt")
        for path in data:
            if path.endswith(".go"):
                require(any(c.get("attachment") == path for c in citations), "unbound Go file")
        return

    io.full_oid(repo, source)
    require(io.git(repo, "cat-file", "-t", source) == b"commit\n", "Accepted SHA")

    def original(commit, name):
        blob = io.git(repo, "cat-file", "blob", f"{commit}:{name}")
        require(blob == io.read(repo / name), f"original changed: {name}")
        return blob

    gate = original(main, GATE)
    handoff = original(main, HANDOFF)
    record = io.decode(handoff)
    require(source.encode() in gate and b"Gate A" in gate and record["kind"] == "implementation"
            and record["handoff"]["commitSha"] == source and GATE in record["handoff"]["artifacts"]
            and any(r["id"] == "scenario" and r["sha"] == source and r["exitCode"] == 0
                    for r in record["results"]), "Gate A mismatch")
    paths = io.git(repo, "ls-tree", "-rz", "--name-only", source, "--", *RUNTIME)
    module = {name: original(source, name) for name in paths.decode().split("\0") if name}
    require("go.mod" in module and all(any(n.startswith(d+"/") for n in module)
            for d in RUNTIME[:-1]) and set(module) <= set(record["scope"]["paths"]), "incomplete module")
    actual = {str(path.relative_to(repo)) for folder in RUNTIME[:-1]
              for path in (repo / folder).rglob("*") if path.is_file() or path.is_symlink()}
    require(actual | {"go.mod"} == module.keys(), "unexpected module contents")
    require(research["citations"], "missing fixed references")
    for c in research["citations"]:
        raw = module[c["path"]]
        lines = raw.splitlines(keepends=True)
        start, end = c["start"], c["end"]
        require(c["sha"] == source and type(start) == type(end) == int and 1 <= start <= end <= len(lines)
                and c["excerpt"].encode() == b"".join(lines[start-1:end]), "source lines")
    scenarios = research["scenarios"]
    require(scenarios and [case["id"] for case in scenarios] == selection["scenarioIds"],
            "Scenario IDs")
    for case in scenarios:
        require(case["mode"] in ("实测", "推演"), "unknown evidence level")
        if case["mode"] == "实测":
            # Only a matching original observation can substantiate a measured trace.
            path = io.relative(case["observation"])
            require(path.startswith("docs/architecture/") and path.endswith(".json")
                    and io.decode(original(main, path)) == dict(sourceSha=source,
                        kind="driver-observation", scenario=case), "unverified measurement")
    return dict(repository=REPOSITORY, main=main, sourceSha=source,
                module=[io.file_info(k, v) for k, v in sorted(module.items())],
                gate=io.file_info(GATE, gate), handoff=io.file_info(HANDOFF, handoff),
                scenarios=scenarios, citations=research["citations"])


def candidate_files(repo, lesson, *, selection=None, current=None, authorization=None,
                    research=None, frozen=None):
    """New path takes a pinned S1 result. Keep legacy Lesson validation intact."""
    if any(v is not None for v in (selection, current, authorization, research, frozen)):
        from course_freeze import freeze
        if not isinstance(selection, dict) or not isinstance(authorization, dict) or (
                not selection.get("sourceSha") or selection.get("sourceSha") != authorization.get("baseline")):
            raise ValueError("S1: invalid source selection")
        return freeze(repo, lesson, selection=selection, current=current, authorization=authorization,
                      research=research, frozen=frozen, domain=_mar_sources)
    from course_render.lesson import Lesson
    from course_render.mar import _ORIGIN, _source_url

    unit = _selection(repo)
    if unit["unit"] != lesson:
        raise ValueError("not the next eligible unit")
    source = _file(repo, _source(lesson))
    directory = source.parent
    actual = set()
    for path in directory.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"symlink in candidate: {path}")
        if path.is_file() and path.relative_to(directory).as_posix() not in RECORDS:
            actual.add(path)
    spec = spec_from_file_location("course_structure", repo / "scripts/check-course-structure.py")
    checker = module_from_spec(spec)
    sys.modules[spec.name] = checker
    spec.loader.exec_module(checker)
    draft = Lesson(source, repo, checker)
    sha = unit["sourceSha"]
    main = _run(repo, "git", "rev-parse", "--verify", "refs/remotes/origin/main^{commit}").decode().strip()
    metadata = [token.content for i, token in enumerate(draft.tokens) if token.type == "inline"
                and token.level == 3 and draft.tokens[i - 2].type == "list_item_open"
                and token.content.startswith("baseSha:")]
    if metadata != [f"baseSha: `{main}`"] or draft.source_sha != sha:
        raise ValueError(f"require baseSha {main} and sourceSha {sha} in candidate metadata")
    if not re.match(rf"{lesson}\b", draft.headings[0].title):
        raise ValueError("lesson ID missing from candidate title")

    declared = {source}
    render = directory / "render.json"
    if render.exists():
        declared.add(render)
    originals = {GATE}
    fixed = set()
    for ref in draft.references:
        url = ref.target.url
        if ref.target.file:
            declared.add(ref.target.file)
            url = ref.token.attrGet("title") or ""
        if url.startswith(_ORIGIN):
            commit, name, _ = _source_url(url)
            if name.endswith(".go") and commit != sha:
                raise ValueError(f"wrong sourceSha: {url}")
            fixed.add((commit, name))
    if declared != actual:
        raise ValueError(f"undeclared attachment or linked production record: {sorted(actual ^ declared)}")
    draft.render()  # Same resource, code and Scenario checks as --render-markdown.
    # The lesson exports the entire Go module and runs integration tests against it.
    names = _run(repo, "git", "ls-tree", "-rz", "--name-only", sha, "--", *RUNTIME)
    fixed.update((sha, name.decode()) for name in names.split(b"\0") if name)
    for commit, name in sorted(fixed):
        _check_blob(repo, commit, name)
        originals.add(name)
    return sorted(originals | {p.relative_to(repo).as_posix() for p in declared})


def _archive(repo):
    version = load_json(_file(repo, f"{VENDOR}/vendor-lock.json"))["version"]
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[\w.-]+)?", version):
        raise ValueError("invalid LDS version")
    return f"{VENDOR}/learning-design-system-{version}.zip"


def build_inputs(repo, lesson):
    paths = {
        "scripts/build-course-preview.py", "scripts/check-course-structure.py", "scripts/course_domain.py",
        "scripts/course_render/requirements.txt", f"{VENDOR}/verify-vendor.mjs",
        f"{VENDOR}/vendor-lock.json", _archive(repo), MAP, "STATUS.md",
        f"{COURSE}/knowledge-map.json", f"{COURSE}/manifest.json", f"{COURSE}/index.html",
        "docs/refactoring/03-Learning-System-V2-Plan.md", HANDOFF, f"{ENGINEERING}/check_handoff.py",
    }
    # The existing structure and map regression tests use the archived HTML as a read-only fixture.
    for pattern in ("docs/course-archive/main-2026-12-14/course-v2/**/*",
                    "scripts/course_render/*.py", "scripts/course_render/*.js", "scripts/test_*.py",
                    "scripts/fixtures/markdown-render/**/*", f"{COURSE}/l[0-9]*/index.html"):
        paths.update(p.relative_to(repo).as_posix() for p in repo.glob(pattern) if p.is_file())
    # copytree follows this one tracked archive alias. Bind its canonical bytes.
    alias = "docs/course-archive/main-2026-12-14/course-v2/pipeline.md"
    if (repo / alias).resolve(strict=True) != repo / COURSE / "pipeline.md":
        raise ValueError("unexpected archived pipeline target")
    paths.remove(alias)
    paths.add(f"{COURSE}/pipeline.md")
    for name in paths:
        _file(repo, name)
    return sorted(paths)


def page_fix_inputs(repo, lesson):
    """Exclude tests, policies, progress, vendor releases and source evidence."""
    return [name for name in build_inputs(repo, lesson)
            if name == "scripts/build-course-preview.py"
            or re.fullmatch(r"scripts/course_render/[^/]+\.(py|js)", name)]


def build_commands(repo, lesson, out):
    py = [sys.executable, "-B"]
    build = [*py, "scripts/build-course-preview.py", "--source", _source(lesson), "--output"]
    preview, repeat = str(out / "preview.html"), str(out / "repeat.html")
    lock, archive = f"{VENDOR}/vendor-lock.json", _archive(repo)
    return [
        ["node", f"{VENDOR}/verify-vendor.mjs", lock, archive],
        ["sha256sum", lock, archive, "scripts/course_render/requirements.txt"],
        [*py, "-c", "from importlib.metadata import version; print({n: version(n) for n in "
         "('markdown-it-py', 'mdurl', 'pillow')})"],
        [*py, "-m", "unittest", "discover", "-s", "scripts", "-p", "test_*.py", "-v"],
        [*py, "scripts/check-course-structure.py", "--render-markdown", _source(lesson)],
        [*build, preview], [*build, repeat], ["cmp", preview, repeat], ["sha256sum", preview],
        [*py, "scripts/check-course-structure.py"], [*py, MAP, "check"],
    ]


def protected_paths(repo):
    roots = [*RUNTIME, ".github", "docs/course-archive", "docs/architecture", "docs/refactoring",
             f"{COURSE}/index.html", f"{COURSE}/manifest.json", f"{COURSE}/knowledge-map.json"]
    for path in (repo / COURSE).iterdir():
        if re.fullmatch(r"l\d+", path.name):
            roots.append(f"{COURSE}/{path.name}")
        elif path.name.endswith("-candidate"):
            roots.extend(f"{COURSE}/{path.name}/{record}" for record in sorted(RECORDS))
    return sorted(roots)


_VIEWPORTS = ((1920, 1080), (1536, 864), (1366, 768), (1280, 720),
              (1024, 768), (390, 844), (320, 900))


class _Preview(HTMLParser):
    """Derive expected coverage from the sealed page independently of smoke-mar."""
    header_roles = {
        "lds-page-header": ("header", "header"),
        "lds-header-inner": ("div", "inner"),
        "lds-brand": ("div", "brand"),
        "lds-header-tools": ("div", "tools"),
        "lds-header-lab": ("a", "lab"),
        "lds-compact-nav": ("select", "nav"),
        "mar-course-name": ("strong", "course"),
        "mar-lesson-title": ("span", "lesson"),
    }

    def __init__(self):
        super().__init__()
        self.folds = self.figures = self.visible = 0
        self.labels = defaultdict(list)
        self.capture = None
        self.header_parts = []
        self.options = []
        self.targets = []
        self.scenarios = []
        self.scenario = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        roles = self.header_roles.keys() & classes
        key = tag if tag in ("title", "h1") else None
        if tag == "option" and self.header_parts and self.header_parts[-1] != "/header":
            self.options.append(attrs["value"])
            self.header_parts.append("option")
        elif roles:
            _check(len(roles) == 1, "native header")
            expected, key = self.header_roles[roles.pop()]
            _check(tag == expected, "native header")
            self.header_parts.append(key)
        else:
            _check(not self.header_parts or self.header_parts[-1] == "/header", "native header")
        if key in ("title", "h1", "course", "lesson"):
            self.labels[key].append("")
            self.capture = (tag, key)
        if tag == "details":
            self.folds += 1
        elif tag == "figure":
            self.figures += 1
            self.visible += not self.folds
        elif tag == "h2" and not self.folds:
            self.targets.append("#" + attrs["id"])
        elif "data-mar-scenario" in attrs:
            self.scenario = attrs["aria-label"].removeprefix("模拟回放：")
        elif self.scenario and tag == "a" and "download" in attrs:
            self.scenarios.append((self.scenario, attrs["download"]))
            self.scenario = None

    def handle_data(self, data):
        if self.capture:
            self.labels[self.capture[1]][-1] += data

    def handle_endtag(self, tag):
        if tag == "title":
            self.title = re.sub(r"[ \t\n\r\f]+", " ", self.labels["title"][0]).strip()
        if self.header_parts and self.header_parts[-1] != "/header":
            self.header_parts.append("/" + tag)
        if self.capture and self.capture[0] == tag:
            self.capture = None
        if tag == "details":
            self.folds -= 1


def _check(ok, step):
    if not ok:
        raise ValueError(f"invalid smoke-mar {step} evidence")


def _numbers(values):
    return isinstance(values, list) and all(type(x) in (int, float) for x in values)


def _header(frame, w, h, page):
    y, box = frame.get("y"), frame.get("header")
    _check(_numbers([y]) and y >= 0 and _numbers(box) and len(box) == 4, "header coordinates")
    left, top, right, bottom = box
    _check(frame.get("title") == page.title and frame.get("visible") is True
           and frame.get("position") == ("sticky" if h > 640 else "static")
           and abs(top if h > 640 else top + y) <= 1
           and abs(left) <= 1 and abs(right - w) <= 1 and 0 < bottom - top < h and bottom < h,
           "header geometry or title")
    return bottom


def _headers(steps, page, initial, zoom, viewport):
    # Include the two sides of the short-height breakpoint even if whole
    # initial observations have been dropped from the log.
    _check({(1200, h) for h in (639, 640, 641)} <= initial
           and {(w, 900) for w in (480, 481, 767, 768, 1199, 1200, 1440)} <= initial
           and list(map(viewport, steps["no-js"])) == [(320, 900)], "header breakpoints")
    expected = [(size, False) for size in [*initial, zoom]] + [((320, 900), True)]
    phases = ["start", "middle", "end"]
    if page.targets:
        phases.extend(["toc", "fragment"])
        target = next((t for t in page.targets if re.search(r"[\u4e00-\u9fff]", t)), page.targets[0])
    samples = defaultdict(list)
    for result in steps["header"]:
        size = viewport(result)
        _check("error" in result and result["error"] is None, "header error")
        phase, no_js = result.get("phase"), result.get("noJS")
        _check(type(no_js) is bool and phase in phases, "header phase")
        bottom = _header(result, *size, page)
        samples[size, no_js, phase].append(result["y"])
        if phase in ("toc", "fragment"):
            rect = result.get("rect")
            _check(result.get("target") == target and _numbers(rect) and len(rect) == 4
                   and -1 <= rect[0] < rect[2] <= size[0] + 1
                   and max(0, bottom) - 1 <= rect[1] < rect[3] <= size[1] + 1
                   and type(result.get("focused")) is bool
                   and (no_js or phase != "toc" or result.get("focused") is True),
                   "header navigation")
    _check(Counter({key: len(values) for key, values in samples.items()}) ==
           Counter((size, js, phase) for size, js in expected for phase in phases), "header coverage")
    for size, no_js in expected:
        for start, middle, end in zip(*(samples[size, no_js, phase] for phase in phases[:3])):
            _check(start == 0 < middle < end and abs(middle - end / 2) <= 1, "header scroll range")


def _scroll(result, page):
    w, h = result["width"], result["height"]
    sticky = w >= 1200 and h > 640
    _check(result["sticky"] is sticky and result["error"] is None, "scroll")
    passes = defaultdict(list)
    lefts, offset = [], 0
    for frame in result["frames"]:
        _check(_numbers([frame["left"], frame["y"]]), "scroll coordinates")
        _header(frame, w, h, page)
        passes[frame["pass"]].append(frame["y"])
        lefts.append(frame["left"])
        centers = frame["centers"]
        _check(centers and _numbers(centers), "scroll centers")
        offset = max(offset, max(abs(x - w / 2) for x in centers))
        target = frame["expected"]
        _check(frame["current"] == target and
               (target in page.targets if page.targets else target is None), "scroll heading")
        for key, size in (("images", page.visible), ("benches", len(page.scenarios))):
            boxes = frame[key]
            _check(isinstance(boxes, list) and len(boxes) == size, key)
            for box in boxes:
                _check(_numbers(box) and len(box) == 4 and box[0] < box[2] and box[1] < box[3], key)
    _check(list(passes) == ["down", "up", "fast-down", "fast-up"], "scroll passes")
    end = passes["down"][-1]
    for name, path in passes.items():
        if name.endswith("up"):
            path.reverse()
        _check(end > 0 and path[0] == 0 and path[-1] == end and
               all(0 < b - a <= h + 1 for a, b in zip(path, path[1:])), name)
    _check(_numbers([result["minLeft"], result["maxLeft"], result["maxOffset"]])
           and min(lefts) == result["minLeft"] and max(lefts) == result["maxLeft"]
           and (not sticky or max(lefts) - min(lefts) <= 1)
           and offset == result["maxOffset"] <= 1, "scroll geometry")


# Frozen S7 cause and L01 header preview. Never select the old rules by markup or report fields.
_HISTORICAL_L01 = frozenset({
    "faa1450a250a9457da5c97c6c9af930ff66dbd685900796fcad8206efa900e67",
    "db6114a7edf67028782b8904b391bbc40baa0f0c5c5d75ef72a43633c29efb7b",
})


def validate_smoke(rows, html):
    historical = hashlib.sha256(html).hexdigest() in _HISTORICAL_L01
    page = _Preview()
    page.feed(html.decode("utf-8"))
    page.close()
    labels = page.labels
    if historical:
        expected = ["header", "inner", "course", "/strong", "lesson", "/span", "/div", "/header"]
        options = []
    else:
        expected = ["header", "inner", "brand", "course", "/strong", "lesson", "/span", "/div", "tools"]
        if page.scenarios:
            expected.extend(["lab", "/a"])
        if page.targets:
            expected.extend(["nav", *(["option", "/option"] * (len(page.targets) + 1)), "/select"])
        expected.extend(["/div", "/div", "/header"])
        options = [""] + [target[1:] for target in page.targets] if page.targets else []
    _check(page.header_parts == expected and page.options == options
           and labels["course"] == ["MAR"]
           and len(labels["title"]) == 1 and labels["title"][0].strip()
           and labels["title"] == labels["h1"] == labels["lesson"], "native header")
    steps = defaultdict(list)
    for row in rows:
        steps[row["step"]].append(row["result"])
    _check("failed" not in steps and len(steps["native zoom after"]) == 1, "run")

    def viewport(result):
        size = result["width"], result["height"]
        _check(all(type(x) is int and x > 0 for x in size), "viewport")
        return size

    sizes = [*_VIEWPORTS, viewport(steps["native zoom after"][0])]
    initial = {viewport(r) for r in steps["initial"]}
    _check(set(_VIEWPORTS) <= initial, "initial")
    _headers(steps, page, initial, sizes[-1], viewport)
    _check(Counter(map(viewport, steps["scroll"])) == Counter(sizes), "scroll")
    # The additional 1440px reflow run also exercises cards and viewers.
    if (1440, 900) in initial:
        sizes.append((1440, 900))
    _check(Counter(map(viewport, steps["cards"])) == Counter(sizes), "cards")
    for result in steps["scroll"]:
        _scroll(result, page)
    for card in steps["cards"]:
        _check(type(card["count"]) is int and card["count"] == len(page.targets)
               and card["invalid"] == -1, "cards")
    viewers = Counter()
    for item in steps["viewer"]:
        _check(item["focused"] is True and _numbers([item["delta"]]) and 0 <= item["delta"] <= 1
               and type(item["index"]) is int, "viewer")
        viewers[viewport(item), item["index"], item["close"]] += 1
    _check(viewers == Counter((size, index, close) for size in sizes
                              for index in range(page.figures) for close in ("Escape", "button")), "viewer")
    _check(Counter((r["scenarioId"], r["file"]) for r in steps["reflow"]) == Counter(page.scenarios),
           "reflow attachments")
    for result in steps["reflow"]:
        sizes = result["sizes"]
        _check(result["preserved"] is True and result["widths"] == [1440, 320, 1024, 1440]
               and len(sizes) == 4 and all(s["overflow"] <= 1 for s in sizes)
               and sizes[0]["width"] > sizes[1]["width"] and (sizes[0]["rows"] < sizes[1]["rows"] if historical
                    else all(s["rows"] == 1 for s in sizes)),
               "reflow")
