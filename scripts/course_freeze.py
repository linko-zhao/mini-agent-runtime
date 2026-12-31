"""S3 only. Seal an authorized native draft, or reconcile a previous receipt read-only."""
import json
import math
import os
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit

from xml.etree import ElementTree as ET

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


_CONTROL_KEYS = {"runId", "agentId", "taskId", "candidateId", "buildId", "pageId",
                 "authorization", "reviewStatus", "approval", "contentStatus"}


def _teaching_json(raw):
    """JSON data may contain decimals. Control records still use the strict C06 codec."""
    def fields(pairs):
        obj = dict(pairs)
        require(len(pairs) == len(obj), "duplicate data key")
        require(not obj.keys() & _CONTROL_KEYS, "management metadata")
        return obj

    def finite(number):
        value = float(number)
        require(math.isfinite(value), "nonfinite data")
        return value

    json.loads(raw.decode("utf-8-sig"), object_pairs_hook=fields, parse_float=finite, parse_constant=finite)


def _markdown_records(text, *, code=False, standalone=False):
    """Check complete JSON values, including those embedded in log messages."""
    control = False

    def inspect(obj):
        nonlocal control
        control |= len(obj.keys() & _CONTROL_KEYS) >= 2
        return obj

    expressions = []
    decoder = json.JSONDecoder(object_hook=inspect)
    end = 0
    for match in re.finditer(r"[\[{]", text):
        start = match.start()
        if start < end:
            continue  # the decoder already visited nested objects
        control = False
        try:
            _, end = decoder.raw_decode(text, start)
        except json.JSONDecodeError:
            continue
        except RecursionError as error:
            raise ValueError("JSON nesting limit") from error
        prefix = text[text.rfind("\n", 0, start)+1:start].strip().lstrip("\ufeff").strip()
        line_end = text.find("\n", end)
        suffix = text[end:line_end if line_end >= 0 else None].strip()
        if not prefix and not suffix:
            _teaching_json(text[start:end].encode())
        elif control and not standalone:
            # Only explicit source spans may carry an assignment or array expression.
            assignment = (re.fullmatch(r"(?:const|let|var)\s+[A-Za-z_$][\w$]*\s*=", prefix)
                          and suffix in ("", ";"))
            array = (not prefix and text[start] == "["
                     and re.fullmatch(r"\.(?:map|filter|reduce)\(.+\);?", suffix))
            require(code and (assignment or array), "management metadata in prose")
            expressions.append((start, end))
    # Protect only validated code literals from reinterpretation as ordinary prose.
    for start, end in reversed(expressions):
        text = text[:start] + "…" + text[end:]
    return text


def _alternative(image):
    return "".join(c.content for c in image.children if c.type in ("text", "text_special", "code_inline"))


def _visible_records(tokens):
    """Reconstruct visible text across list, quote, style and paragraph boundaries."""
    stream = []
    for token in tokens:
        if token.type == "fence":
            stream.append(_markdown_records(token.content, code=True))
        elif token.type == "inline":
            for child in token.children:
                if child.type in ("softbreak", "hardbreak"):
                    stream.append("\n")
                elif child.type == "code_inline":
                    stream.append(_markdown_records(child.content, code=True))
                elif child.type == "image":
                    stream.append(_alternative(child))
                elif child.type in ("text", "text_special"):
                    stream.append(child.content)
                if child.attrGet("title"):
                    _markdown_records(child.attrGet("title"))
        else:
            continue
        stream.append("\n")
    _markdown_records("".join(stream))


def _svg(raw):
    """Embedded images must be self-contained, including their decoded XML references."""
    text = raw.decode("utf-8-sig")
    require(not re.search(r"(?i)<!DOCTYPE|<!ENTITY|<\?(?!xml\s)", text), "active SVG declaration")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as error:
        raise ValueError("malformed SVG") from error
    ns = "{http://www.w3.org/2000/svg}"
    require(root.tag in ("svg", ns + "svg"), "SVG root")
    ids = {}
    for node in root.iter():
        if "id" in node.attrib:
            require(node.attrib["id"] not in ids, "duplicate SVG id")
            ids[node.attrib["id"]] = node
    for node in root.iter():
        tag = node.tag.removeprefix(ns).lower()
        require("{" not in tag and tag not in {"script", "foreignobject", "iframe", "object",
                "embed", "audio", "video", "set", "discard", "handler"} and not tag.startswith("animate"),
                "active SVG element")
        for key, value in node.attrib.items():
            attr = key.split("}")[-1].lower()
            require(not attr.startswith("on") and attr != "base", "active SVG attribute")
            if attr in ("href", "src", "data"):
                require(value.startswith("#") and value[1:] in ids, "SVG reference")
        for value in [*node.attrib.values(), *([node.text or ""] if tag == "style" else [])]:
            require("\\" not in value and "/*" not in value, "SVG CSS escape")
            for target in re.findall(r"url\(\s*#([\w.-]+)\s*\)", value):
                require(target in ids, "missing SVG paint reference")
            _offline(re.sub(r"url\(\s*#[\w.-]+\s*\)", "", value))
    # Keep labels separate: one Scenario's observation cannot substantiate another.
    labels = []
    for node in root.iter():
        if node.tag.removeprefix(ns).lower() in ("text", "title", "desc"):
            # itertext joins nested tspan and textPath text in reading order.
            labels.append("".join(node.itertext()))
        for key in ("aria-label", "aria-description", "title"):
            if key in node.attrib:
                labels.append(node.attrib[key])
        for key in ("aria-labelledby", "aria-describedby"):
            if key in node.attrib:
                refs = node.attrib[key].split()
                require(refs and all(ref in ids for ref in refs), "missing SVG label reference")
                labels.append(" ".join("".join(ids[ref].itertext()) for ref in refs))
    _markdown_records("\n".join(labels))
    return labels


def _markdown(data, research):
    try:
        from markdown_it import MarkdownIt
    except ImportError as error:
        raise ValueError("S3 needs markdown-it-py (3 or 4)") from error
    body = data["content.md"].decode("utf-8-sig")
    require("\x00" not in body, "invalid text")
    # JSON whitespace may span several Markdown paragraphs. Inspect it before tokenization.
    _markdown_records(body.replace("\r\n", "\n").replace("\r", "\n"), standalone=True)
    parser = MarkdownIt("commonmark").enable(["table", "strikethrough"])
    # Unsafe schemes normally fall back to plain text in CommonMark. Fail closed here.
    validate = parser.validateLink

    def checked(url):
        allowed = validate(url)
        require(allowed, "unsafe URL")
        return allowed

    parser.validateLink = checked
    tokens = parser.parse(body)
    _visible_records(tokens)
    require(tokens[0].tag == "h1" and tokens[3].type == "paragraph_open", "H1 then introduction")
    headings, links, images, fragments = [], [], [], []
    visible, code, urls, titles = [], [], [], []
    paragraphs, maps, diagrams = [], [], []
    diagram_starts = []
    shown = []
    svg_labels = {}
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
            shown.append((section, token.content))
            if token.info.strip() == "mermaid":
                require(not re.search(r"%%\{|^---|\bclick\b|://", token.content, re.M | re.I),
                        "active diagram")
                mermaid = True
                images.append("mermaid")
                diagrams.append(token.content)
                diagram_starts.append(len(visible))
                maps.append(("mermaid", section))
            elif token.info.strip().lower() not in ("text", "plaintext", "console", "output"):
                code.append(token.content)
        if token.type != "inline":
            continue
        line = ""
        for child in token.children:
            require(child.type != "html_inline", "raw HTML")
            if child.type in ("text", "text_special", "code_inline"):
                line += child.content
            image = child.type == "image"
            if not image and child.type != "link_open":
                continue
            if image:
                alternative = _alternative(child)
                shown.append((section, alternative))
            if child.attrGet("title"):
                shown.append((section, child.attrGet("title")))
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
                if name.lower().endswith(".svg"):
                    if name not in svg_labels:
                        svg_labels[name] = _svg(data[name])
                    shown.extend((section, label) for label in svg_labels[name])
                if image:
                    require(name != "mermaid", "reserved image name: mermaid")
                    require(alternative.strip() and not any(c.type in ("image", "html_inline")
                            for c in child.children), "missing or unsafe alternative text")
                    images.append(name)
                    maps.append((name, section))
                else:
                    links.append((name, section))
                    title = child.attrGet("title")
                    if title and title.startswith("https://"):
                        titles.append((name, title))
        shown.append((section, line.strip()))
        if tokens[index-1].type != "heading_open":
            visible.append(line.strip())
            paragraphs.append((section, line.strip()))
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
    if diagrams:
        captions = research["figures"]["mermaid"]
        if isinstance(captions, str):
            captions = [captions]
        require(isinstance(captions, list) and len(captions) == len(diagrams), "diagram count")
        for start, end, caption in zip(diagram_starts, diagram_starts[1:] + [len(visible)], captions):
            require(caption.strip() and caption in "\n".join(visible[start:end]), "diagram conclusion")
    for name in set(images) - {"mermaid"}:
        explanation = research["figures"][name]
        require(explanation.strip() and explanation in text, "static diagram conclusion")
    require(set(urls) == set(research.get("optionalLinks", [])), "unbound external links")
    return dict(headings=headings, links=links, images=images, text=text,
                paragraphs=paragraphs, maps=maps, diagrams=diagrams,
                display=[value for _, value in shown],
                shown=shown, diagram_starts=diagram_starts,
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
                    _teaching_json(data[name])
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
        if name.lower().endswith(".json"):
            if name != "render.json":
                _teaching_json(data[name])
        else:
            # Logs, JSON lines and plain source can share the same filename extension.
            try:
                text = data[name].decode("utf-8-sig")
            except UnicodeDecodeError:
                pass  # Binary attachments still require a matching origin and digest.
            else:
                _markdown_records(text.replace("\r\n", "\n").replace("\r", "\n"), code=True)
        if name in extras - names and name.lower().endswith(".svg"):
            _svg(data[name])
    require(set(research["resources"]) == names | (extras - {"render.json"}), "resource origins")
    for name, source in research["resources"].items():
        require(source["origin"].strip() and source["sha256"] == io.sha(data[name]), f"resource {name}")
    return [io.file_info(name, data[name]) for name in sorted(data)]


def _commit(repo, base, parent, additions, message, objects):
    """Content-addressed commits without checkout, staging, filters, hooks or a temporary index."""
    def object_id(kind, data):
        oid = _git(repo, "hash-object", "-t", kind, "--stdin", data=data).decode().strip()
        objects[oid] = (kind, data)
        return oid

    def tree(prefix, children):
        entries = {}
        for record in _git(repo, "ls-tree", "-z", base, "--", prefix or ".").split(b"\0"):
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
    timestamp = _git(repo, "show", "-s", "--format=%ct", base).decode().strip()
    ident = f"S3 <freeze@invalid> {timestamp} +0000"
    commit = (f"tree {tree('', additions)}\nparent {parent}\nauthor {ident}\n"
              f"committer {ident}\n\n{message} [skip ci]\n").encode()
    return object_id("commit", commit)


def _seal(repo, selection, data, files, evidence, write):
    base, root = selection["main"], selection["resourceRoot"]
    candidate = io.digest(dict(schema="candidate.v1", files=files))
    # Compute identities before writing. A retry after ref publication can be entirely read-only.
    objects = {}
    additions = {root+"/"+k: v for k, v in data.items()}
    archive = _commit(repo, base, base, additions, "S3 archive", objects)
    manifest = ".m2/manifest.json"
    raw = io.encode(dict(schema="m2.v1", selection=selection, archiveCommit=archive,
                         candidateId=candidate, files=files, evidenceDigest=io.digest(evidence)))
    additions.update({manifest: raw, ".m2/domain.json": io.encode(evidence)})
    record = _commit(repo, base, archive, additions, "S3 record", objects)
    ref = "refs/m2/" + record
    existing = _git(repo, "for-each-ref", "--format=%(refname) %(objectname) %(symref)", ref)
    publish = write and not existing
    if publish:
        for oid, (kind, content) in objects.items():
            actual = _git(repo, "hash-object", "-w", "-t", kind, "--stdin", data=content)
            require(actual.decode().strip() == oid, "Git object mismatch")
    else:
        require(existing == f"{ref} {record} \n".encode(), "missing or conflicting archive ref")
    origin = dict(repository=evidence["repository"], baseCommit=base, archiveCommit=archive,
                  recordCommit=record, manifest=io.file_info(manifest, raw), resourceRoot=root,
                  lessonId=selection["lessonId"], candidateId=candidate, kind="new")
    for commit in (archive, record):
        require(io.extract(repo, commit, root) == files, "frozen archive mismatch")
    require(_git(repo, "cat-file", "blob", record+":"+manifest) == raw and
            _git(repo, "cat-file", "blob", record+":.m2/domain.json") == io.encode(evidence),
            "record mismatch")
    blob = _git(repo, "rev-parse", record+":"+manifest).decode().strip()
    return dict(origin=origin, files=files, inputDigest=candidate, evidence=evidence,
                manifestBlob=blob), publish


def _facts(proof):
    # The location of a copy in the draft is an S3 binding, not a research fact.
    return {**proof, "citations": [{k: v for k, v in c.items() if k != "attachment"}
                                    for c in proof["citations"]]}


def freeze(repo, lesson, *, selection, current, authorization, research, frozen, domain, static=None):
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
            previous = frozen["evidence"]["research"]
            sources = research["resources"]
            old = previous["resources"]
            require(io.encode(_facts(proof)) == io.encode(_facts(frozen["evidence"]["proof"]))
                    and research["teaching"] == previous["teaching"]
                    and all(sources[k]["origin"] == old[k]["origin"] for k in sources.keys() & old.keys()),
                    "source changed")
        stage = "S3"
        data = _read(repo / root)
        doc = _markdown(data, research)
        if static is not None:
            static(doc, research)
        for citation in research["citations"]:
            if "attachment" in citation:
                require(citation["attachment"] in data, "missing citation attachment")
        files = _inventory(data, doc, research, authorization["render"])
        evidence = dict(repository=proof["repository"], proof=proof, research=research,
                        mermaid=doc["mermaid"])
        stage = "S2"
        domain(repo, selection, research, doc=doc, data=data)
        stage = "S3"
        result, publish = _seal(repo, selection, data, files, evidence, frozen is None)
        result["roots"] = stamps
        require(data == _read(repo / root), "unstable draft")
        stage = "S1"
        require(_roots(repo, selection, authorization) == stamps, "root changed")
        stage = "S3"
        record = result["origin"]["recordCommit"]
        ref = "refs/m2/" + record
        if publish:
            _git(repo, "update-ref", "--no-deref", ref, record, "0" * len(record))
        if frozen is not None:
            require(io.encode(result) == io.encode(frozen), "receipt mismatch")
        require(_git(repo, "rev-parse", "--verify", ref).decode().strip() == record, "lost archive")
        stage = "S1"
        require(_roots(repo, selection, authorization) == stamps, "root changed on publication")
        return io.decode(io.encode(result))
    except (OSError, subprocess.CalledProcessError, ValueError, KeyError, TypeError, IndexError,
            AttributeError) as error:
        raise ValueError(f"{stage}: {error}") from error
