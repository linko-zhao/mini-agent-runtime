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


M2_PAGE_CHECKS = {
    "functional": "V08 V09 V10 V12 V13 keyboard reduced-motion deep-links source-selection reset "
                  "MAR-01 MAR-02 MAR-03 MAR-05",
    "visual": "V11 V14 focus readability continuous-scroll states MAR-03 MAR-04 MAR-06",
    "domain": "V09 V12 V13 fidelity source downloads scenario prediction state counts failure "
              "simulation-boundary gate-b-materials gate-b-experiment gate-b-understanding gate-b-page gate-b-evidence",
    "delivery": "scope chain authority gates risks protected inventory destination delivery-id",
}


M2_PLAIN_CHECKS = {
    "functional": "V08 V09 V10 V12 V13 keyboard reduced-motion deep-links source-selection MAR-01 MAR-02 MAR-05",
    "visual": "V11 V14 focus readability continuous-scroll MAR-04 MAR-06",
    "domain": "V09 V12 V13 fidelity source downloads scenario prediction state counts failure "
              "simulation-boundary static-goals static-steps static-answers",
    "delivery": M2_PAGE_CHECKS["delivery"] + " static-complete",
}


def required_checks(role, lesson, target="preview", *, selection=None):
    if selection is not None:
        _guard(lesson, selection)
        if role in M2_PAGE_CHECKS:
            _require(target in ("preview", selection["target"]), "wrong page target")
            checks = ("C05-no-render " + M2_PLAIN_CHECKS[role] if selection["target"] == "plain"
                      else M2_PAGE_CHECKS[role])
            if role == "delivery":
                return checks.split()
            return ("C07 C08 offline width-320 width-390 width-768 width-1440 zoom-200 no-js " + checks).split()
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


def _source(lesson, *, selection=None):
    if selection is not None:
        _guard(lesson, selection)
        return selection["resourceRoot"] + "/content.md"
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


def _digest(value):
    raw = json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def _require(condition, reason):
    if not condition:
        raise ValueError("S1: " + reason)


def _unique(values):
    return isinstance(values, list) and len(set(values)) == len(values)


def _identifier(value):
    return isinstance(value, str) and value != "next" and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", value)


def _mapping(graph):
    """Check the complete map, including segments outside today's authorization."""
    units, lessons, expected = {}, {}, []
    seen = graph["knowledge"].keys()
    for key, dependencies in graph["knowledge"].items():
        _require(_identifier(key) and _unique(dependencies) and set(dependencies) <= seen,
                 "unknown, repeated or cyclic knowledge prerequisite")
    remaining = dict(graph["knowledge"])
    while remaining:
        ready = [k for k, deps in remaining.items() if not (remaining.keys() & set(deps))]
        _require(ready, "cyclic knowledge prerequisite")
        for k in ready:
            del remaining[k]
    stages = graph["stages"]
    _require(_unique(stages) and all(map(_identifier, stages)), "stage IDs")
    retired = set(graph["retired"])
    aliases = defaultdict(set)
    for unit in graph["units"]:
        uid = unit["unitId"]
        level = unit["level"]
        _require(_identifier(uid) and uid not in units and uid not in retired, "unit ID")
        _require(unit["stageId"] in stages and level in ("base", "advanced", "expert"), "stage or level")
        _require(unit["knowledge"] and _unique(unit["knowledge"]) and set(unit["knowledge"]) <= seen,
                 "knowledge references")
        size = unit["segments"]
        _require(type(size) is int and size > 0, "unit segments")
        _require(_unique([(a["version"], a["id"]) for a in unit["legacyIds"]]), "duplicate legacy ID")
        for alias in unit["legacyIds"]:
            _require(_identifier(alias["id"]) and _identifier(alias["version"])
                     and 1 <= alias["first"] <= alias["last"] <= size, "legacy range")
            aliases[alias["id"]].update((uid, i) for i in range(alias["first"], alias["last"]+1))
        for category, keys in unit["prerequisites"].items():
            _require(category in ("knowledge", "handoff", "practice", "publish") and _unique(keys),
                     "prerequisite type or duplicates")
            for key in keys:
                if category == "knowledge":
                    _require(key in seen, "unknown knowledge")
                else:
                    _require(key in units and units[key]["level"] in ("base", level),
                             "unknown, cyclic or optional prerequisite")
        units[uid] = unit
        expected.extend([uid, i] for i in range(1, size + 1))

    actual = []
    for item in graph["lessons"]:
        name, parts = item["lessonId"], item["parts"]
        _require(_identifier(name) and _identifier(item["version"]) and name not in lessons
                 and name not in units and name not in retired, "lesson identity")
        _require(parts and type(item["capacity"]) is int and len(parts) <= item["capacity"], "capacity")
        group = [units[uid] for uid, index in parts if uid in units and type(index) is int]
        _require(len(group) == len(parts) and len({(u["level"], u["stageId"], u["kind"]) for u in group}) == 1,
                 "incompatible segments")
        if name in aliases:
            _require(aliases[name] == {tuple(p) for p in parts}, "ambiguous legacy identity")
        actual.extend(parts)
        lessons[name] = item
    _require(actual == expected and actual, "missing, duplicate or reordered segment")
    return units, lessons


def legacy_lookup(graph, version, alias):
    units, lessons = _mapping(graph)
    return [(name, uid, i) for name, item in lessons.items() for uid, i in item["parts"]
            for old in units[uid]["legacyIds"] if (version, alias) == (old["version"], old["id"])
            and old["first"] <= i <= old["last"]]


def _resource(value):
    from pathlib import PurePosixPath
    path = PurePosixPath(value)
    _require(path.parts and str(path) == value and not path.is_absolute()
             and all(_identifier(part) for part in path.parts), "unsafe isolated resource root")
    return path


def _candidate_root(resource):
    path = _resource(resource)
    protected = {*RUNTIME, ".github", "docs", "scripts", "tests", "tools", "AGENTS.md", "STATUS.md",
                 "README.md", "DESIGN.md", "TEACHING-GUIDE.md"}
    _require(path.parts[0].casefold() not in {p.casefold() for p in protected}, "protected root")
    return path


def _lesson_digest(fixed):
    return _digest([fixed.get(k) for k in ("lessonId", "version", "parts", "resourceRoot", "mappingDigest")])


def _guard(lesson, selection):
    _require(selection.get("contract") == "m2.v1" and lesson == selection.get("lessonId")
             and _identifier(lesson) and lesson in selection.get("resources", {})
             and selection["resources"][lesson] == selection.get("resourceRoot"),
             "lesson outside fixed selection")
    _require(selection.get("lessonDigest") == _lesson_digest(selection), "changed lesson binding")
    _candidate_root(selection["resourceRoot"])


def _s1_git(repo, *args):
    result = subprocess.run(["git", "--no-replace-objects", "--no-lazy-fetch", *args],
                            cwd=repo, capture_output=True)
    _require(result.returncode == 0, "unavailable Git evidence")
    return result.stdout


def _authorize(auth, ctx, graph, lessons):
    from pathlib import Path
    names = auth["lessons"]
    _require(names and _unique(names) and set(names) <= lessons.keys()
             and set(names) == auth["resources"].keys(), "unauthorized or unmapped lesson")
    _require(auth["courseId"] == graph["courseId"] and auth["mappingDigest"] == _digest(graph)
             and auth["main"] == ctx["main"] and re.fullmatch("[a-f0-9]{40}|[a-f0-9]{64}", ctx["main"])
             and ctx["gateVersion"] and graph["version"], "course, mapping, main or gate")
    target = auth["target"]
    builder = auth.get("builder", "legacy")
    if target == "content":
        _require(builder is auth["mode"] is auth["render"] is None, "content recipe")
    else:
        _require(target in ("plain", "domain") and builder in ("legacy", "toolkit")
                 and auth["mode"] in ("single", "directory")
                 and auth["render"] in (None, "render.json")
                 and (target != "plain" or auth["render"] is None), "page recipe")
    root = Path(auth["roots"]["git"])
    main = Path(auth["roots"]["main"])
    _require(root.is_absolute() and root.resolve() == root and main.is_absolute() and main.resolve() == main
             and not root.is_relative_to(main) and not main.is_relative_to(root), "isolation")
    occupied = {p.name.casefold() for p in main.iterdir()}
    if graph["courseId"] == REPO or (main / ".git").exists():
        _require((main / ".git").exists() and _s1_git(main, "rev-parse", "--verify", "HEAD^{commit}").strip()
                 == auth["main"].encode(), "main commit mismatch")
        names = _s1_git(main, "ls-tree", "-z", "--name-only", auth["main"])
        occupied.update(os.fsdecode(n).casefold() for n in names.split(b"\0"))
    paths = []
    for resource in auth["resources"].values():
        relative = _candidate_root(resource)
        _require(relative.parts[0].casefold() not in occupied, "existing main path")
        path = root / relative
        for parent in relative.parents:
            directory = root / parent
            _require(not directory.is_symlink() and (not directory.exists() or directory.is_dir()), "resource parent")
        _require(path.resolve() == path and not path.is_symlink() and (not path.exists() or path.is_dir()),
                 "resource escape or file")
        key = Path(resource.casefold())
        _require(all(not key.is_relative_to(p) and not p.is_relative_to(key) for p in paths), "resource alias")
        paths.append(key)


def _proof(value):
    return isinstance(value, str) and bool(re.fullmatch("[a-f0-9]{64}", value))


def _qualification(checks):
    missing = [name for name, (ok, _) in checks.items() if not ok]
    return dict(ok=not missing, basis=[name for name in checks if name not in missing],
                reason="ready" if not missing else "missing: " + ", ".join(missing),
                missing=missing, resume=min((checks[k][1] for k in missing), default=None))


def _qualify(auth, ctx, item, blockers, publication):
    target, name = auth["target"], item["lessonId"]
    state = ctx["states"].get(name, {})
    same = (state.get("version") == item["version"] and state.get("target") == target
            and state.get("courseId") == auth["courseId"])
    ready = (same and state.get("content") == "Content Ready" and _proof(state.get("approval"))
             and _proof(state.get("candidateId")))
    page = target != "content"
    verified = same and state.get("page") == "Verified" and _proof(state.get("pageId"))
    content = _qualification({"authorization and route": (True, "S1"), **blockers})
    base = {"content": (content["ok"], "S1"), "Content Ready": (ready, "S5")}
    build = _qualification({
        **base, "page authorization": (page and auth.get("build") is True, "S1"),
        "builder": (ctx.get("builder") == auth.get("builder", "legacy") and page, "S6"),
        "tool lock": (_proof(ctx.get("toolLock")), "S6"),
        "environment": (_proof(ctx.get("environment")), "S6"),
        "frozen input": (_proof(state.get("candidateId")), "S3"),
    })
    handoff = _qualification({
        **base, **{key: (_proof(state.get(key)), "S5")
                   for key in ("materials", "professional", "practice", "transfer")},
        **({"Verified": (verified, "S7")} if page else {}),
    })
    publish = _qualification({
        "domain": (target == "domain", "S1"), "handoff": (handoff["ok"], handoff["resume"]),
        "Delivered": (same and state.get("delivery") == "Delivered" and _proof(state.get("deliveryId")), "S8"),
        **publication, "transaction": (_proof(ctx.get("transaction")), "S8"),
        "publication authorization": (_proof(auth.get("publish", {}).get(name)), "S1"),
    })
    reached = ready and (not page or verified)
    progress = content["ok"] and not reached and (not ready or build["ok"])
    return dict(content=content, build=build, handoff=handoff, publish=publish), reached, progress


def _evaluate(repo, auth, ctx, graph, units, item):
    name = item["lessonId"]
    group = [units[key] for key in dict.fromkeys(uid for uid, _ in item["parts"])]
    level = group[0]["level"]
    evidence, checks, publication = {}, {}, {}
    if level != "base":
        checkpoint = ctx.get("checkpoint", {})
        checks["optional entry"] = (
            auth.get("enter") == name and auth.get("checkpoint") == checkpoint
            and checkpoint.get("unitId") == group[0]["checkpoint"]
            and _proof(checkpoint.get("snapshot")) and _proof(checkpoint.get("isolation")), "S1")
        evidence["checkpoint"] = checkpoint
    # A split continuation needs evidence for the preceding segment.
    first, index = item["parts"][0]
    if index > 1:
        label = f"{first}:{index-1}"
        prior = ctx["facts"].get("segments", {}).get(label)
        checks["segment:" + label] = (_proof(prior), "S1")
        evidence["segment:" + label] = prior
    for unit in group:
        for category, keys in unit["prerequisites"].items():
            for key in keys:
                label = category + ":" + key
                fact = ctx["facts"].get(category, {}).get(key)
                if category == "publish":
                    publication[label] = (_proof(fact), "S1")
                else:
                    checks[label] = (_proof(fact), "S1")
                    evidence[label] = fact
    engineering = _engineering(repo, auth, ctx, group)
    checks["engineering"] = (bool(engineering), "S1")
    qualifications, reached, progress = _qualify(auth, ctx, item, checks, publication)
    fixed = dict(contract="m2.v1", runId=ctx["runId"], courseId=graph["courseId"],
                 lessonId=name, version=item["version"],
                 parts=item["parts"], units=group, level=level, stageId=group[0]["stageId"],
                 graphVersion=graph["version"], mappingDigest=auth["mappingDigest"],
                 authorizationDigest=_digest(auth), gateVersion=ctx["gateVersion"], main=ctx["main"],
                 resourceRoot=auth["resources"][name], resources=auth["resources"],
                 sourceSha=auth["baseline"], baseline=auth["baseline"], target=auth["target"],
                 scenarioIds=list(dict.fromkeys(s for u in group for s in u["scenarioIds"])),
                 prerequisites=evidence, engineering=engineering)
    fixed["lessonDigest"] = _lesson_digest(fixed)
    return fixed, qualifications, reached, progress


def _select_v3(repo, lesson, auth, ctx, selection):
    graph = ctx["graph"]
    _require(graph["courseId"] in (REPO, "C"), "course namespace")
    _require(str(repo) == auth["roots"]["main"], "main repository")
    if graph["courseId"] == REPO:
        _mar_graph(repo, graph)
        for item in graph["lessons"]:
            if re.fullmatch("L[0-9]+", item["lessonId"]):
                _require(item["parts"] == [["U-" + item["lessonId"], 1]], "reserved MAR legacy ID")
    units, lessons = _mapping(graph)
    _authorize(auth, ctx, graph, lessons)
    _require(re.fullmatch(r"[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}",
                          ctx["runId"]), "missing or invalid runId")
    lock = ctx["lock"]
    if selection is not None:
        _require(lock == ctx["runId"] == selection["runId"] and lesson in ("next", selection["lessonId"]),
                 "lock or lesson")
        lesson = selection["lessonId"]
    else:
        _require(lock is None, "occupied run")
    if auth.get("enter") is not None:
        _require(auth["enter"] in auth["lessons"] and lesson in ("next", auth["enter"]), "different optional lesson")
        lesson = auth["enter"]
        _require(units[lessons[lesson]["parts"][0][0]]["level"] != "base", "entry is optional only")
    _require(lesson == "next" or lesson in auth["lessons"], "lesson is not authorized")
    rejected = {}
    for name, item in lessons.items():
        if name not in auth["lessons"] or lesson not in ("next", name):
            continue
        fixed, q, reached, progress = _evaluate(repo, auth, ctx, graph, units, item)
        if selection is not None:
            before, after = selection["prerequisites"], fixed["prerequisites"]
            changed = {key for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
            changed.update(q["content"]["missing"])
            _require(not changed, "changed or missing prerequisites: " + ", ".join(sorted(changed)))
            _require(_digest(fixed) == _digest(selection), "changed selection")
        if progress or (selection is not None and q["content"]["ok"]):
            return json.loads(json.dumps(dict(selection=fixed, qualifications=q)))
        rejected[name] = dict(qualifications=q, reached=reached)
    return dict(selection=None, qualifications=q, rejected=rejected, resume="S1")


def return_to_base(selection, current, outcome):
    _require(selection["level"] in ("advanced", "expert") and outcome in ("completed", "aborted", "failed"),
             "optional exit")
    checkpoint = selection["prerequisites"]["checkpoint"]
    _require(current["checkpoint"] == checkpoint and _proof(current.get("quarantine"))
             and _proof(current.get("normal")) and _proof(current.get("fault")), "base snapshot or recheck")
    return dict(checkpoint)


def _module(name, path):
    from pathlib import Path
    spec = spec_from_file_location(name, Path(__file__).resolve().parents[1] / path)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _mar_graph(repo, graph):
    mapping = _module("course_map", MAP)
    try:
        for name in (mapping.PLAN, mapping.ROADMAP):
            _file(repo, name)
        expected = mapping.projection(repo, electives="K18" in graph["knowledge"])
        # Only subdivision and the corresponding full legacy span may
        # change in the authorized composition. Keep all local evidence.
        for ref, unit in zip(expected["units"], graph["units"]):
            ref["segments"] = unit.get("segments")
            for alias in ref["legacyIds"]:
                alias["last"] = ref["segments"]
        for key in ("courseId", "version", "topics", "knowledge", "stages", "units"):
            _require(graph[key] == expected[key], "changed MAR route: " + key)
    except mapping.MapError as error:
        raise ValueError(str(error)) from error


def _r0(repo, sha, group):
    mapping = _module("course_map", MAP)
    checker = _module("check_handoff", ENGINEERING + "/check_handoff.py")
    try:
        return _accepted_scope(repo, sha, group, mapping, checker)
    except (mapping.MapError, checker.HandoffError, OSError, ValueError, KeyError, TypeError):
        return None


def _accepted_scope(repo, sha, group, mapping, checker):
    status = _file(repo, "STATUS.md").read_text()
    rows = mapping.table_rows(status, r"^\| (R\d+[a-z]?) \|.*$")
    stages = mapping.unique_rows(rows, "stage")
    stage = group[0]["stageId"]
    if stage not in stages or stage != "R0" or sha != mapping.R0_SHA:
        return None
    row = stages[stage]["cells"]
    if len(row) != 6 or row[2] != f"**Accepted**，SHA `{sha}`":
        return None
    record = load_json(_file(repo, HANDOFF))
    proof = record["handoff"]
    if (checker.validate(record)["status"] != "ready" or record["kind"] != "implementation"
            or proof["commitSha"] != sha or GATE not in proof["artifacts"]):
        return None
    index = f"{COURSE}/knowledge-map.json"
    topics = {t["id"]: t for t in load_json(_file(repo, index))["topics"]}
    paths = set()
    for unit in group:
        for key in unit["knowledge"]:
            implemented = [item for item in topics[key]["implemented"] if item["stage"] == stage]
            if not implemented or not any(item["stage"] == stage for item in topics[key]["acceptedEvidence"]):
                return None
            for item in implemented:
                paths.update(item["paths"])
        mapping.require_gate_a(_file(repo, GATE), sha, unit["scenarioIds"])
    if not paths or not paths.issubset(record["scope"]["paths"]):
        return None
    for path in sorted(paths):
        _check_blob(repo, sha, path)
    # Only the approved local R0 originals, never an arbitrary "ready" JSON.
    pins = {HANDOFF: "1fc7a896bec317cf428463110747c6d53aebc15f25ad9da36a5225ea60eb583d",
            GATE: "4b963f0dccbe621215e673fee7cf507be48ad12a3cdeebf75a3b291e40c821d1",
            index: "587d16a5d150b8fff4017d25028e2f72d69c4f889e9e8528f63c0e1feef80ae1"}
    if any(hashlib.sha256(_file(repo, k).read_bytes()).hexdigest() != v for k, v in pins.items()):
        return None
    return dict(stageId=stage, sourceSha=sha, paths=sorted(paths), originals=pins)


def _engineering(repo, auth, ctx, group):
    stage, kind = group[0]["stageId"], group[0]["kind"]
    sha = auth["baseline"]
    if not re.fullmatch("[a-f0-9]{40}|[a-f0-9]{64}", sha):
        return None
    if kind == "implementation":
        return _r0(repo, sha, group)
    if kind not in ("review", "increment", "theory"):
        return None
    record = ctx["engineering"].get(stage, {})
    if (record.get("sourceSha") != sha or record.get("kind") != kind or not _proof(record.get("approval"))
            or any(u["unitId"] not in record["units"] for u in group)):
        return None
    if auth["courseId"] == REPO:
        original = record["original"]
        _resource(original)
        try:
            # A tree can resolve <sha>:<path> too. Bind the exact commit first.
            if _s1_git(repo, "rev-parse", "--verify", sha + "^{commit}").strip() != sha.encode():
                return None
            blob = _s1_git(repo, "cat-file", "blob", f"{sha}:{original}")
            if (auth["approvals"][stage] != _digest(record) or blob != _file(repo, original).read_bytes()
                    or hashlib.sha256(blob).hexdigest() != record["approval"]):
                return None
        except (OSError, ValueError):
            return None
    return record


def select(repo, lesson, authorization, *, context=None, selection=None):
    if authorization.get("contract") == "m2.v1":
        try:
            return _select_v3(repo, lesson, authorization, context, selection)
        except (KeyError, TypeError, IndexError, AttributeError, OSError) as error:
            raise ValueError(f"S1: incomplete mapping or evidence: {error}") from error
    _require(authorization.get("contract") in (None, "legacy", "1.0.0")
             and context is None and selection is None, "unsupported selection contract")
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


def build_inputs(repo, lesson, *, s6=None):
    if s6 is not None:
        import toolkit_evidence_receipt as receipt
        import toolkit_evidence_inputs as io
        auth, fixed, frozen = s6["authorization"], s6["selection"], s6["candidate"]
        io.require(lesson == fixed["lessonId"] and auth.get("builder", "legacy") == "toolkit"
                   and auth.get("build", True) is True and auth["target"] in ("plain", "domain")
                   and fixed["target"] == auth["target"] and fixed["authorizationDigest"] == io.digest(auth)
                   and auth["mode"] in ("single", "directory") and frozen["origin"]["kind"] == "new",
                   "S1: unauthorized Toolkit source or recipe")
        render = auth["render"]
        io.require(render == ("render.json" if any(f["path"] == "render.json" for f in frozen["files"]) else None)
                   and (not render or auth["target"] == "domain"), "S3: enhancement mismatch")
        return dict(selection=fixed, candidate=frozen, tool=receipt.tool_files(repo))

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


def build_commands(repo, lesson, out, *, s6=None):
    if s6 is not None:
        from pathlib import Path
        import toolkit_evidence_inputs as io
        auth = s6["authorization"]
        io.require(out == Path(auth["roots"]["temp"]) / "runs", "S1: output root")
        native = build_inputs(repo, lesson, s6=s6)
        calls = s6["calls"][-2:]
        io.require(len(set(calls)) == 2 and calls[-1] == s6["activeCall"], "S6: missing invocation")
        # C04 emits both check and build commands for each independent invocation.
        return [dict(action="build", mode=auth["mode"], enhanced=auth["render"] is not None,
                     mermaid=False, peer=peer, run=None, native=native) for peer in (None, calls[0])]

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


def page_downloads(packet):
    """Only Markdown download links. Images and enhancement files need not be downloadable."""
    from course_freeze import _markdown, _read
    from course_engine import m2_source
    doc = _markdown(_read(m2_source(packet)), packet["research"])
    return {name for name, _ in doc["links"]}


class _ScenarioText(HTMLParser):
    """Separate learnable body text from alternative claims and hidden subtrees."""
    void = set("area base br col embed hr img input link meta param source track wbr".split())

    def __init__(self):
        super().__init__()
        self.hidden = []
        self.parts = []
        self.labels = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        style = re.sub(r"\s+", "", (values.get("style") or "").lower())
        invisible = (tag in ("head", "script", "style", "template", "title")
                     or "hidden" in values or (values.get("aria-hidden") or "").lower() == "true"
                     or re.search(r"(?:^|;)(?:display:none|visibility:(?:hidden|collapse)|"
                                  r"content-visibility:hidden|opacity:0(?:\.0+)?)(?:!important)?(?:;|$)", style))
        if self.hidden or invisible:
            if tag not in self.void:
                self.hidden.append(tag)
            return
        self.labels.extend(v for k, v in attrs if v and k in ("alt", "title", "aria-label", "aria-description"))
        if tag in ("p", "li", "br", "summary", "div", "tr", "h1", "h2", "h3"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if self.hidden and tag == self.hidden[-1]:
            self.hidden.pop()

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def validate_visible_scenarios(packet, text):
    cases = packet["candidate"]["evidence"]["proof"]["scenarios"]
    _scenario_markers(cases, text.splitlines())
    # A case can span paragraphs and recur in an answer section. Stop each
    # passage at the next ID, even when both labels are on the same line.
    ids = "|".join(re.escape(case["id"]) for case in cases)
    parts = re.split(r"(?<![A-Za-z0-9_-])(" + ids + r")(?![A-Za-z0-9_-])", text)
    passages = defaultdict(list)
    for name, body in zip(parts[1::2], parts[2::2], strict=True):
        passages[name].append(body)
    for case in cases:
        scope = "\n".join(passages[case["id"]])
        for key in ("input", "prediction", "steps", "snapshot", "counts", "feedback", "answer"):
            _require(case[key] in scope, "S7: missing visible Scenario " + key)
        _require(scope.index(case["prediction"]) < scope.index(case["answer"]), "S7: answer leaks prediction")


def _workbench_controls(rows, count):
    """Check DESIGN §5/7 on mounted controls, including the last keyboard step."""
    from course_engine import require
    widths = [set() for _ in range(count)]
    finished = set()
    for cell, action, data in rows:
        if "-js1-" not in cell or not isinstance(data, dict) or "work" not in data:
            continue
        require(len(data["work"]) == count, "S7: missing workbench instance")
        step = re.search(r"(?:^|-)(step\d+|terminal|final)$", action)
        for i, work in enumerate(data["work"]):
            if work.get("state") != "ready":
                continue
            # The probe records disabled as a boolean for buttons/selects, absent for output.
            controls = [c for c in work["controls"] if type(c.get("disabled")) is bool]
            if not controls or not any(c["box"]["height"] for c in controls):
                continue  # collapsed; require measured controls after opening below
            width = data["width"]
            widths[i].add(width)
            focus = data.get("focus", {})
            for control in controls:
                primary = control.get("primary") or step and focus.get("id") == control["id"]
                minimum = 44 if primary and width <= 530 else 40
                box = control["box"]
                require(min(box["width"], box["height"]) >= minimum, "S7: undersized workbench control")
            if not step:
                continue
            # Recognize a final frame via explicit state or displayed n/n, not a fixed case ID.
            terminal = (step[1] in ("terminal", "final") or work.get("done") is True or
                        any(re.search(r"(?<!\d)([1-9]\d*)\s*/\s*\1(?!\d)", c.get("text", ""))
                            for c in work["controls"]))
            if terminal:
                rect = focus.get("box")
                require(focus.get("tag", "").upper() not in ("", "BODY", "HTML") and rect
                        and 0 <= rect["top"] < rect["bottom"] <= data["height"]
                        and 0 <= rect["left"] < rect["right"] <= width
                        and not any(c["disabled"] and c["id"] and c["id"] == focus.get("id") for c in controls),
                        "S7: lost terminal workbench focus")
                finished.add(i)
    require(len(finished) == count and all({320, 390, 768, 1440} <= seen for seen in widths),
            "S7: incomplete workbench observations")


def validate_page(packet, observed, evidence_dir):
    """Toolkit pages use the S3 Scenario proof, never a legacy smoke identity."""
    from course_engine import at, parse, read, require
    auth = packet["auth"]
    target = auth["target"]
    research = packet["candidate"]["evidence"]["research"]
    entries = {"single": "lesson.html", "directory": "lesson/index.html"}
    require(target in ("plain", "domain") and target == packet["selection"]["target"]
            and packet["page"]["entry"] == entries.get(auth["mode"]) and research == packet["research"],
            "S7: wrong target, entry or research version")
    enhanced = "enhancement" in research
    require(auth["render"] == ("render.json" if enhanced else None)
            and enhanced == any(f["path"] == "render.json" for f in packet["candidate"]["files"])
            and (not enhanced or target == "domain"), "S7: missing or downgraded enhancement")
    benches = research["enhancement"]["config"].get("workbench", []) if enhanced else []
    if benches and packet["role"] == "visual":
        require(observed.get("coordinates"), "S7: missing workbench observations")
        _workbench_controls(parse(read(at(evidence_dir, observed["coordinates"]))), len(benches))
    if packet["role"] != "domain":
        return
    cases = packet["candidate"]["evidence"]["proof"]["scenarios"]
    actual = observed["scenarios"]
    _require(cases and len(actual) == len(cases), "S7: missing Scenario")
    view = _ScenarioText()
    view.feed(read(at(evidence_dir / "中文 空格", packet["page"]["entry"])).decode("utf-8"))
    view.close()
    text = "".join(view.parts)
    _scenario_markers(cases, view.labels, require_all=False)
    validate_visible_scenarios(packet, text)
    for source, row in zip(cases, actual, strict=True):
        for key in ("id", "mode", "input", "prediction", "steps", "snapshot", "counts", "feedback", "answer"):
            _require(row[key] == source[key], "S7: wrong Scenario " + key)
