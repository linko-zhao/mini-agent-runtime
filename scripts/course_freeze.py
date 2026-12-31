"""S3 only. Seal an authorized native draft, or reconcile a previous receipt read-only."""
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit

import toolkit_evidence_inputs as io
from toolkit_evidence_inputs import require


def _git(repo, *args, data=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1", GIT_OPTIONAL_LOCKS="0",
               GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, GIT_LITERAL_PATHSPECS="1")
    return subprocess.run(["git", "-c", "core.hooksPath=/dev/null", *args], cwd=repo,
                          input=data, env=env, capture_output=True, check=True).stdout


def _roots(repo, selection, auth):
    roots = auth["roots"]
    require(roots["git"] == str(repo), "wrong adapter repository")
    paths = []
    stamps = {}
    for key in ("main", "git", "log", "temp", "out"):
        path = Path(roots[key])
        require(str(path) == roots[key] and path.is_absolute() and path.is_dir()
                and path.resolve(strict=True) == path, f"unsafe root {key}")
        info = path.stat()
        stamp = [info.st_dev, info.st_ino, info.st_mode]
        require(stamp not in stamps.values() and all(not path.is_relative_to(other)
                and not other.is_relative_to(path) for other in paths), "overlapping roots")
        stamps[key] = stamp
        paths.append(path)
    gd = repo / ".git"
    require(gd.is_dir() and not gd.is_symlink() and not any(
        (gd / name).exists() for name in ("commondir", "worktrees", "objects/info/alternates",
                                        "objects/info/http-alternates", "info/grafts")), "shared Git")
    for directory, dirs, files in os.walk(gd, onerror=_raise):
        for name in dirs + files:
            item = Path(directory) / name
            require(not item.is_symlink() and (item.is_dir() or item.is_file() and item.stat().st_nlink == 1),
                    "Git storage alias")
    for root in paths[:2]:
        require(_git(root, "rev-parse", "--show-toplevel") == os.fsencode(root) + b"\n"
                and _git(root, "rev-parse", "HEAD").decode().strip() == selection["main"],
                "wrong root or baseline")
    require(all(path in (repo, gd) for path in io.repository_paths(repo)), "Git worktree")
    for storage in io.repository_paths(paths[0]):
        require(all(not root.is_relative_to(storage) and not storage.is_relative_to(root)
                    for root in paths[1:]), "overlap with main Git storage")
    return stamps


def _raise(error):
    raise error


def _path(name):
    name = io.relative(name.removeprefix("./"))
    require(".git" not in name.lower().split("/") and ":" not in name, "unsafe resource")
    return name


def _read(root):
    snapshot = io.tree(root, strict=True)
    data = {e["path"]: io.read(root / _path(e["path"])) for e in snapshot["entries"]
            if e["type"] == "file"}
    parents = {str(p) for name in data for p in Path(name).parents}
    require(all(e["type"] != "dir" or e["path"] in parents for e in snapshot["entries"]),
            "empty directory cannot be archived")
    return data


def _markdown(data, research):
    try:
        from markdown_it import MarkdownIt
    except ImportError as error:
        raise ValueError("S3 needs markdown-it-py (3 or 4)") from error
    body = data["content.md"].decode("utf-8-sig")
    require("\x00" not in body, "invalid text")
    parser = MarkdownIt("commonmark").enable(["table", "strikethrough"])
    # Unsafe schemes normally fall back to plain text in CommonMark. Fail closed here.
    validate = parser.validateLink

    def checked(url):
        allowed = validate(url)
        require(allowed, "unsafe URL")
        return allowed

    parser.validateLink = checked
    tokens = parser.parse(body)
    require(tokens[0].tag == "h1" and tokens[3].type == "paragraph_open", "H1 then introduction")
    headings, links, images, fragments = [], [], [], []
    visible, code, urls, titles = [], [], [], []
    section = ()
    level = 0
    mermaid = False
    for index, token in enumerate(tokens):
        require(token.type != "html_block", "raw HTML")
        if token.type == "heading_open":
            n = int(token.tag[1:])
            title = "".join(c.content for c in tokens[index+1].children
                            if c.type in ("text", "code_inline")).strip()
            require(title and not token.level and (n != 1 or not index) and n <= level+1, "heading")
            level = n
            section = section[:n-2] + (title,) if n > 1 else ()
            if section:
                headings.append(section)
        if token.type in ("code_block", "fence"):
            require(token.type == "fence" and len(token.info.split()) <= 1, "language-only fence")
            if token.info.strip() == "mermaid":
                require(not re.search(r"%%\{|^---|\bclick\b|://", token.content, re.M | re.I),
                        "active diagram")
                mermaid = True
                images.append("mermaid")
            else:
                code.append(token.content)
        if token.type != "inline":
            continue
        line = ""
        for child in token.children:
            require(child.type != "html_inline", "raw HTML")
            if child.type in ("text", "code_inline"):
                line += child.content
            image = child.type == "image"
            if not image and child.type != "link_open":
                continue
            url = child.attrGet("src" if image else "href")
            target = urlsplit(url)
            if target.scheme == "https":
                require(not image and target.hostname and not target.username
                        and url in research.get("optionalLinks", []), "remote dependency")
                urls.append(url)
            elif url.startswith("#") and not image:
                fragments.append(unquote(url[1:], errors="strict"))
            else:
                require(not (target.scheme or target.netloc or target.query or target.fragment),
                        "nonlocal resource")
                name = _path(unquote(target.path, errors="strict"))
                require(name in data and name not in ("content.md", "render.json"), f"resource {name}")
                if image:
                    require(child.content.strip() and not any(c.type in ("image", "html_inline")
                            for c in child.children), "missing or unsafe alternative text")
                    images.append(name)
                    if name.lower().endswith(".svg"):
                        svg = data[name].decode()
                        require(not re.search(r"(?i)\bon\w+\s*=|<!DOCTYPE|<foreignObject", svg),
                                "active SVG")
                        _offline(svg)
                else:
                    links.append((name, section))
                    title = child.attrGet("title")
                    if title and title.startswith("https://"):
                        titles.append((name, title))
        if tokens[index-1].type != "heading_open":
            visible.append(line.strip())
    require(visible[0] and all(sum(h[-1] == f for h in headings) == 1 for f in fragments),
            "introduction or anchor")
    text = "\n".join(visible)
    teaching = research["teaching"]
    for field in "goal conditions steps state result conclusion answer limits".split():
        excerpt = teaching[field]
        require(excerpt.strip() and excerpt in text and not re.search("点击查看|联网查看", excerpt),
                f"missing static {field}")
    require(text.index(teaching["steps"]) < text.index(teaching["answer"]), "static answer order")
    require(set(images) == set(research.get("figures", {})), "figure inventory")
    for name in images:
        explanation = research["figures"][name]
        require(explanation.strip() and explanation in text, "static diagram conclusion")
    require(set(urls) == set(research.get("optionalLinks", [])), "unbound external links")
    return dict(headings=headings, links=links, images=images, text=text,
                mermaid=mermaid, code=code, urls=urls, titles=titles)


def _offline(text):
    require(not re.search(r"(?i)://|//[\w.]|\b(?:fetch|import|export|XMLHttpRequest|WebSocket|"
                          r"EventSource|sendBeacon|eval)\b|<script|url\s*\(",
                          text.replace("http://www.w3.org/2000/svg", "")), "external or active input")


def _enhance(data, doc, design):
    config = io.decode(data["render.json"])
    require(io.encode(config) == io.encode(design["config"])
            and design["basis"].strip() and design["purpose"].strip()
            and config and set(config) <= {"collapse", "preview", "workbench"}, "enhancement design")
    used = set()
    extras = {"render.json"}
    for kind, bindings in config.items():
        require(isinstance(bindings, list) and bindings, "bindings")
        for rule in bindings:
            allowed = {"section"}
            if kind != "collapse":
                allowed.add("resource")
            if kind == "workbench":
                allowed.update(("script", "style"))
            require(set(rule) <= allowed, "unknown configuration field")
            section = None
            if "section" in rule:
                require(isinstance(rule["section"], list), "section path")
                path = tuple(rule["section"])
                section, = [h for h in doc["headings"] if h == path or (h[-1],) == path]
            target = section
            if "resource" in rule:
                name = _path(rule["resource"])
                target, = [(n, h) for n, h in doc["links"] if n == name and (not section or h == section)]
                if kind == "workbench":
                    io.decode(data[name])
                else:
                    data[name].decode()
            require(target and target not in used and (kind != "preview" or "resource" in rule),
                    "missing or conflicting binding")
            used.add(target)
            if kind == "workbench":
                script = _path(rule["script"])
                require(script.endswith(".js"), "workbench script")
                js = data[script].decode()
                require(re.search(r"function\s+mount\s*\(\s*container\s*,\s*data\s*\)", js),
                        "missing mount")
                _offline(js)
                extras.add(script)
                if "style" in rule:
                    style = _path(rule["style"])
                    css = data[style].decode()
                    require("\\" not in css, "CSS escape")
                    _offline(css)
                    extras.add(style)
    return extras


def _inventory(data, doc, research, render):
    names = {n for n, _ in doc["links"]} | (set(doc["images"]) - {"mermaid"})
    extras = set()
    if render is not None:
        require(render == "render.json", "unknown render input")
        extras = _enhance(data, doc, research["enhancement"])
    else:
        require("enhancement" not in research, "unselected enhancement")
    require(set(data) == names | extras | {"content.md"}, "unreferenced or missing input")
    for name in names | extras:
        require(Path(name).stem.lower() not in {"review", "design", "lesson-source", "approval",
                "status", "manifest", "run", "report", "evidence", "sources", "state", "authorization"},
                "management record")
        require(not name.lower().endswith((".html", ".htm", ".mjs")) and
                (not name.lower().endswith((".css", ".js")) or name in extras), "active attachment")
        if name.lower().endswith(".json") and name not in extras:
            obj = io.decode(data[name])
            require(not isinstance(obj, dict) or not set(obj) & {
                "runId", "agentId", "taskId", "candidateId", "buildId", "pageId", "authorization",
                "reviewStatus", "approval", "contentStatus"}, "management metadata")
    require(set(research["resources"]) == names | (extras - {"render.json"}), "resource origins")
    for name, source in research["resources"].items():
        require(source["origin"].strip() and source["sha256"] == io.sha(data[name]), f"resource {name}")
    return [io.file_info(name, data[name]) for name in sorted(data)]


def _commit(repo, parent, additions, message, write):
    """Content-addressed commits without checkout, staging, filters, hooks or a temporary index."""
    def object_id(kind, data):
        flags = ["-w"] if write else []
        return _git(repo, "hash-object", *flags, "-t", kind, "--stdin", data=data).decode().strip()

    def tree(prefix, children):
        entries = {}
        for record in _git(repo, "ls-tree", "-z", parent, "--", prefix or ".").split(b"\0"):
            if record:
                header, path = record.decode().split("\t", 1)
                mode, _, oid = header.split()
                entries[path.removeprefix(prefix)] = (mode.lstrip("0"), oid)
        groups = {}
        for name, blob in children.items():
            first, _, rest = name.partition("/")
            groups.setdefault(first, {})[rest] = blob
        for name, group in groups.items():
            if "" in group:
                require(name not in entries and len(group) == 1, "base path occupied")
                entries[name] = ("100644", object_id("blob", group[""]))
            else:
                require(name not in entries or entries[name][0] == "40000", "base path conflict")
                entries[name] = ("40000", tree(prefix + name + "/", group))
        raw = b"".join(f"{mode} {name}\0".encode() + bytes.fromhex(oid)
                       for name, (mode, oid) in sorted(entries.items(),
                       key=lambda item: item[0] + ("/" if item[1][0] == "40000" else "")))
        return object_id("tree", raw)

    # Synthetic Git metadata inherits the baseline time, never an audit timestamp.
    timestamp = _git(repo, "show", "-s", "--format=%ct", parent).decode().strip()
    ident = f"S3 <freeze@invalid> {timestamp} +0000"
    commit = (f"tree {tree('', additions)}\nparent {parent}\nauthor {ident}\n"
              f"committer {ident}\n\n{message} [skip ci]\n").encode()
    return object_id("commit", commit)


def _seal(repo, selection, data, files, evidence, write):
    base, root = selection["main"], selection["resourceRoot"]
    candidate = io.digest(dict(schema="candidate.v1", files=files))
    archive = _commit(repo, base, {root+"/"+k: v for k, v in data.items()}, "S3 archive", write)
    manifest = ".m2/manifest.json"
    raw = io.encode(dict(schema="m2.v1", selection=selection, archiveCommit=archive,
                         candidateId=candidate, files=files, evidenceDigest=io.digest(evidence)))
    record = _commit(repo, archive, {manifest: raw, ".m2/domain.json": io.encode(evidence)},
                     "S3 record", write)
    origin = dict(repository=evidence["repository"], baseCommit=base, archiveCommit=archive,
                  recordCommit=record, manifest=io.file_info(manifest, raw), resourceRoot=root,
                  lessonId=selection["lessonId"], candidateId=candidate, kind="new")
    for commit in (archive, record):
        require(io.extract(repo, commit, root) == files, "frozen archive mismatch")
    require(_git(repo, "cat-file", "blob", record+":"+manifest) == raw and
            _git(repo, "cat-file", "blob", record+":.m2/domain.json") == io.encode(evidence),
            "record mismatch")
    return dict(origin=origin, files=files, inputDigest=candidate, evidence=evidence,
                manifestBlob=_git(repo, "rev-parse", record+":"+manifest).decode().strip())


def freeze(repo, lesson, *, selection, current, authorization, research, frozen, domain):
    stage = "S1"
    try:
        require(selection["contract"] == authorization["contract"] == "m2.v1"
                and lesson == selection["lessonId"] and lesson in authorization["lessons"]
                and lesson != "next" and selection["courseId"] and selection["version"]
                and selection["main"] == authorization["main"]
                and selection["resourceRoot"] == authorization["resources"][lesson]
                and selection["mappingDigest"] == authorization["mappingDigest"]
                and selection["authorizationDigest"] == io.digest(authorization)
                and io.encode(current["selection"]) == io.encode(selection)
                and current["qualifications"]["content"]["ok"] is True, "selection no longer valid")
        root = _path(selection["resourceRoot"])
        require(root == selection["resourceRoot"] and root.split("/")[0] != ".m2", "content root")
        stamps = _roots(repo, selection, authorization)
        if frozen is not None:
            require(stamps == frozen["roots"], "root replacement")
        stage = "S2"
        proof = domain(repo, selection, research)
        if frozen is not None:
            require(io.encode(proof) == io.encode(frozen["evidence"]["proof"])
                    and research["teaching"] == frozen["evidence"]["research"]["teaching"],
                    "source changed")
        stage = "S3"
        data = _read(repo / root)
        doc = _markdown(data, research)
        files = _inventory(data, doc, research, authorization["render"])
        evidence = dict(repository=proof["repository"], proof=proof, research=research,
                        mermaid=doc["mermaid"])
        stage = "S2"
        domain(repo, selection, research, doc=doc, data=data)
        stage = "S3"
        result = _seal(repo, selection, data, files, evidence, frozen is None)
        result["roots"] = stamps
        require(data == _read(repo / root), "unstable draft")
        stage = "S1"
        require(_roots(repo, selection, authorization) == stamps, "root changed")
        stage = "S3"
        record = result["origin"]["recordCommit"]
        ref = "refs/m2/" + record
        if frozen is None:
            _git(repo, "update-ref", "--no-deref", ref, record, "0" * len(record))
        else:
            require(io.encode(result) == io.encode(frozen), "receipt mismatch")
        require(_git(repo, "rev-parse", "--verify", ref).decode().strip() == record, "lost archive")
        stage = "S1"
        require(_roots(repo, selection, authorization) == stamps, "root changed on publication")
        return io.decode(io.encode(result))
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError, TypeError, IndexError,
            AttributeError) as error:
        raise ValueError(f"{stage}: {error}") from error
