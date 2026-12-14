"""MAR adapter for one production run. All file names are repository relative."""

import json
import os
import re
import subprocess
import sys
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


def candidate_files(repo, lesson):
    """Validate links and bindings as the renderer does, without generating a preview."""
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
