"""C03/C06 read-only Git extraction and independent protection witnesses."""
import base64
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import unicodedata


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _reject(value):
    raise ValueError(f"invalid number: {value}")


def _unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "duplicate key")
    return data


def encode(obj):
    def check(value):
        if isinstance(value, dict):
            for key, item in value.items():
                require(isinstance(key, str), "non-string key")
                check(item)
        elif isinstance(value, list):
            for item in value:
                check(item)
        else:
            require(type(value) in (str, int, bool, type(None)), "invalid JSON type")
    check(obj)
    return json.dumps(obj, ensure_ascii=False, allow_nan=False, sort_keys=True,
                      separators=(",", ":")).encode()


def decode(data):
    obj = json.loads(data.decode("utf-8"), object_pairs_hook=_unique,
                     parse_float=_reject, parse_constant=_reject)
    encode(obj)  # also reject unpaired surrogate escapes
    return obj


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(obj):
    return sha(encode(obj))


def relative(path):
    require(isinstance(path, str) and unicodedata.normalize("NFC", path) == path
            and "\\" not in path and not re.match(r"^[A-Za-z]:", path)
            and not any(unicodedata.category(c) in ("Cc", "Cs") for c in path)
            and not {"", ".", ".."}.intersection(path.split("/")), f"unsafe path: {path!r}")
    return path


def file_info(rel, data):
    return dict(path=relative(rel), size=len(data), sha256=sha(data))


def _directory(path):
    require(path.is_absolute() and ".." not in path.parts and path.resolve(strict=True) == path
            and stat.S_ISDIR(path.lstat().st_mode), f"unsafe directory: {path}")


def _stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)


def _regular(path, info, *, whole):
    require(stat.S_ISREG(info.st_mode), f"not regular: {path}")
    with os.fdopen(os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as stream:
        require(_stamp(info) == _stamp(os.fstat(stream.fileno())), f"changed: {path}")
        result = stream.read() if whole else hashlib.file_digest(stream, "sha256").hexdigest()
        require(_stamp(info) == _stamp(path.lstat()), f"unstable: {path}")
        return result


def read(path):
    _directory(path.parent)
    info = path.lstat()
    require(info.st_nlink == 1, f"alias: {path}")
    return _regular(path, info, whole=True)


def write(path, data):
    """Publish once by link, only inside the caller's private directory."""
    _directory(path.parent)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        stream.write(data)
        stream.flush()
        os.fchmod(stream.fileno(), 0o444)
        os.fsync(stream.fileno())
    os.link(stream.name, path)
    os.unlink(stream.name)
    fd = os.open(path.parent, os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def tree(root, *, repository=False, strict=False):
    _directory(root)
    entries, stamps = [], {}

    def visit(path):
        info = path.lstat()
        stamps[path] = _stamp(info)
        mode = info.st_mode
        size = fingerprint = None
        if stat.S_ISDIR(mode):
            kind = "dir"
            for child in path.iterdir():
                if repository and path == root and child.name == ".git":
                    continue
                visit(child)
        elif not strict and stat.S_ISLNK(mode):
            kind = "symlink"
            data = os.readlink(os.fsencode(path))
            size, fingerprint = len(data), sha(data)
        else:
            require(not strict or info.st_nlink == 1, f"alias: {path}")
            kind, size = "file", info.st_size
            fingerprint = _regular(path, info, whole=False)
        permissions = f"{stat.S_IMODE(mode):04o}"
        if path != root:
            entries.append(dict(path=relative(path.relative_to(root).as_posix()), type=kind,
                                mode=permissions, size=size, sha256=fingerprint))
        return permissions

    root_mode = visit(root)
    for path, stamp in stamps.items():
        require(_stamp(path.lstat()) == stamp, f"unstable: {path}")
    return dict(rootMode=root_mode, entries=sorted(entries, key=lambda e: e["path"]))


def _files(snapshot):
    return [{k: e[k] for k in ("path", "size", "sha256")}
            for e in snapshot["entries"] if e["type"] == "file"]


def inventory(root):
    return _files(tree(root, strict=True))


def _git(repo, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_OPTIONAL_LOCKS="0", LC_ALL="C", GIT_NO_REPLACE_OBJECTS="1",
               GIT_NO_LAZY_FETCH="1", GIT_LITERAL_PATHSPECS="1")
    return subprocess.run(["git", *args], cwd=repo, env=env, capture_output=True)


def git(repo, *args):
    process = _git(repo, *args)
    process.check_returncode()
    return process.stdout


def repository_paths(repo):
    """Include sibling worktrees and separate Git storage before any write."""
    yield repo
    for flag in ("--git-dir", "--git-common-dir"):
        raw = git(repo, "rev-parse", "--path-format=absolute", flag)
        yield Path(os.fsdecode(raw.removesuffix(b"\n"))).resolve(strict=True)
    listing = git(repo, "worktree", "list", "--porcelain", "-z")
    require(listing.startswith(b"worktree ") and listing.endswith(b"\0\0"), "worktrees")
    for record in listing.split(b"\0"):
        if record.startswith(b"worktree "):
            path = Path(os.fsdecode(record[9:]))
            require(path.is_absolute(), "worktree path")
            yield path.resolve()


def full_oid(repo, value):
    fmt = git(repo, "rev-parse", "--show-object-format")
    length = {b"sha1\n": 40, b"sha256\n": 64}[fmt]
    require(len(value) == length and re.fullmatch(r"[0-9a-f]+", value), "full object ID required")


def _blobs(repo, commit, root):
    full_oid(repo, commit)
    require(git(repo, "cat-file", "-t", commit) == b"commit\n", "not a commit")
    listing = git(repo, "ls-tree", "-rz", "--full-tree", commit, "--", relative(root) + "/")
    require(listing.endswith(b"\0"), f"missing tree: {root}")
    seen = set()
    for entry in listing[:-1].split(b"\0"):
        header, path = entry.decode().split("\t", 1)
        mode, kind, oid = header.split()
        require(kind == "blob" and mode in ("100644", "100755")
                and path.startswith(root + "/"), f"not a normal blob: {path}")
        name = relative(path[len(root) + 1:])
        require(name not in seen, f"duplicate: {name}")
        seen.add(name)
        yield name, "0444" if mode == "100644" else "0555", git(repo, "cat-file", "blob", oid)


def git_tree(repo, commit, root):
    entries, dirs = [], set()
    for path, mode, data in _blobs(repo, commit, root):
        entries.append(dict(file_info(path, data), mode=mode, type="file"))
        dirs.update(p.as_posix() for p in Path(path).parents if p != Path("."))
    entries.extend(dict(path=p, type="dir", mode="0555", size=None, sha256=None) for p in dirs)
    return dict(rootMode="0555", entries=sorted(entries, key=lambda e: e["path"]))


def extract(repo, commit, root, source=None):
    expected = git_tree(repo, commit, root)
    if source is not None:
        _directory(source)
        require(not any(source.iterdir()), "nonempty source")
        for name, mode, data in _blobs(repo, commit, root):
            dest = source / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            write(dest, data)
            if mode == "0555":
                dest.chmod(0o555)
        for entry in reversed(expected["entries"]):
            if entry["type"] == "dir":
                (source / entry["path"]).chmod(0o555)
        source.chmod(0o555)
        require(tree(source, strict=True) == expected, "archive copy mismatch")
    return _files(expected)


def _manifest(repo, origin):
    for field in ("baseCommit", "archiveCommit", "recordCommit"):
        full_oid(repo, origin[field])
    path = relative(origin["manifest"]["path"])
    raw = git(repo, "cat-file", "blob", origin["recordCommit"] + ":" + path)
    require(file_info(path, raw) == origin["manifest"], "manifest mismatch")
    return raw


def freeze(repo, r, *, native=None):
    import toolkit_evidence_domain as domain
    if native is None:
        origin, files, mermaid = domain.archive(repo, r / "source")
    else:
        write(r / "control/native.json", encode(native))
        origin, files, mermaid = domain.native_archive(repo, r / "source", native)
    write(r / "control/manifest", _manifest(repo, origin))
    return origin, files, mermaid


def _git_state(repo):
    symbolic = _git(repo, "symbolic-ref", "-q", "HEAD")
    require(symbolic.returncode in (0, 1), "cannot resolve HEAD")
    refs = git(repo, "for-each-ref", "--format=%(refname) %(objectname)").decode()
    return (git(repo, "rev-parse", "HEAD").decode().removesuffix("\n"),
            symbolic.stdout.decode().removesuffix("\n") if not symbolic.returncode else None,
            dict(line.split(" ") for line in refs.split("\n") if line),
            git(repo, "ls-files", "--stage", "-z"),
            git(repo, "status", "--porcelain=v1", "-z", "-uall", "--ignored=matching"))


def local(repo, watch):
    _directory(repo)
    require(git(repo, "rev-parse", "--show-toplevel") == os.fsencode(repo) + b"\n", "wrong root")
    initial = _git_state(repo)
    data = tree(repo, repository=True)
    require(_git_state(repo) == initial, "unstable Git state")
    head, ref, refs, index, status = initial
    watch = sorted(relative(p) for p in watch)
    require(len(watch) == len(set(watch)), "duplicate watch path")
    absent = sorted(set(watch).difference(e["path"] for e in data["entries"]))
    data.update(head=head, headRef=ref, refs=refs, watch=watch, absent=absent,
                indexSha256=sha(index), gitStatus=base64.b64encode(status).decode())
    return data, index, status


def state(path):
    return dict(source=str(path), kind="state", value=decode(read(path)))


def preview(path):
    _directory(path.parent)
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        require(path not in path.parent.iterdir(), "absence unconfirmed")
        return dict(source=str(path), kind="absent", value=None,
                    proof=dict(directory=str(path.parent), missing=path.name))
    if stat.S_ISDIR(mode):
        return dict(source=str(path), kind="tree", value=tree(path, strict=True))
    return dict(source=str(path), kind="file", value=file_info(path.name, read(path)))


def _external(proof):
    return {k: v["value"]["sha256"] if v["kind"] == "file" else digest(v["value"])
            for k, v in proof.items()}


def snapshot(repo, r, phase):
    import toolkit_evidence_domain as domain
    require(phase in ("before", "after"), "bad phase")
    control = r / "control"
    data, index, status = local(repo, domain.WATCH)
    write(control / f"{phase}.index", index)
    write(control / f"{phase}.status", status)
    proof = domain.protect(repo, phase)
    write(control / f"{phase}.external.json", encode(proof))
    if phase == "before":
        domain.validate(repo, proof)
    return dict(local=data, external=_external(proof))


def diff(first, second):
    a, b = ({e["path"]: e for e in entries} for entries in (first, second))
    return sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k))


def changes(before, after, prefix=""):
    if not isinstance(before, dict) or not isinstance(after, dict):
        return [] if encode(before) == encode(after) else [prefix]
    result = []
    for key in before.keys() | after.keys():
        pointer = prefix + "/" + key.replace("~", "~0").replace("/", "~1")
        if key not in before or key not in after:
            result.append(pointer)
        else:
            result.extend(changes(before[key], after[key], pointer))
    return sorted(result)


def _validate_local(repo, data):
    require(set(data) == {"rootMode", "entries", "head", "headRef", "refs", "gitStatus",
                          "indexSha256", "watch", "absent"}, "local fields")
    require(re.fullmatch(r"[0-7]{4}", data["rootMode"]), "root mode")
    full_oid(repo, data["head"])
    for ref, oid in data["refs"].items():
        require(ref.startswith("refs/") and len(oid) == len(data["head"])
                and re.fullmatch(r"[a-f0-9]+", oid), "Git ref")
    if data["headRef"] is not None:
        require(data["refs"][data["headRef"]] == data["head"], "HEAD mismatch")
    for e in data["entries"]:
        require(set(e) == {"mode", "type", "path", "size", "sha256"}
                and re.fullmatch(r"[0-7]{4}", e["mode"]), "local entry")
        if e["type"] == "dir":
            require(e["size"] is None and e["sha256"] is None, "directory metadata")
        else:
            require(e["type"] in ("file", "symlink") and type(e["size"]) is int
                    and e["size"] >= 0 and re.fullmatch(r"[0-9a-f]{64}", e["sha256"]), "entry metadata")


def verify_inputs(repo, r, request, before, after):
    import toolkit_evidence_domain as domain
    control = r / "control"
    if request is not None:
        require(encode(request["before"]) == encode(before["local"]), "before mismatch")
        if request["action"] != "doctor":
            if request["origin"]["kind"] == "new":
                raw = read(control / "native.json")
                native = decode(raw)
                require(raw == encode(native), "native copy")
                origin, files, mermaid = domain.native_archive(repo, None, native)
            else:
                require(not os.path.lexists(control / "native.json"), "historical source substitution")
                origin, files, mermaid = domain.archive(repo, None)
            require(encode([request[k] for k in ("origin", "files", "mermaid")])
                    == encode([origin, files, mermaid]), "origin mismatch")
            require(read(control / "manifest") == _manifest(repo, origin), "manifest witness")
            frozen = git_tree(repo, origin["archiveCommit"], origin["resourceRoot"])
        else:
            frozen = dict(rootMode="0555", entries=[])
        require(tree(r / "source", strict=True) == frozen, "frozen tree changed")
    sources = kinds = None
    for phase, item in (("before", before), ("after", after)):
        data = item["local"]
        require(sha(read(control / f"{phase}.index")) == data["indexSha256"]
                and base64.b64encode(read(control / f"{phase}.status")).decode() == data["gitStatus"],
                "Git witness mismatch")
        _validate_local(repo, data)
        paths = [relative(e["path"]) for e in data["entries"]]
        require(paths == sorted(set(paths)) and data["watch"] == sorted(domain.WATCH)
                and data["absent"] == sorted(set(domain.WATCH) - set(paths)), "invalid watch")
        raw = read(control / f"{phase}.external.json")
        proof = decode(raw)
        require(encode(proof) == raw and _external(proof) == item["external"], "external mismatch")
        current = {k: v["source"] for k, v in proof.items()}
        require(sources is None or sources == current, "changed external sources")
        sources = current
        domain.validate(repo, proof)
        # A file can contain the exact JSON bytes hashed for absence or a tree.
        if kinds is None:
            kinds = {k: v["kind"] for k, v in proof.items()}
        else:
            for key, old in kinds.items():
                new = proof[key]["kind"]
                require(old == new, f"changed external kind for {key}: {old} -> {new}")
