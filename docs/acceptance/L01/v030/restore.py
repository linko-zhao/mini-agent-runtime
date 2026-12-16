"""将 v020、header 和本轮增量按 SHA-256 重组到指定目录下的 mar39。"""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
import json
import sys

here = Path(__file__).resolve().parent
root = Path(sys.argv[1]) / "mar39"
manifest = json.loads((here / "mar39.json").read_text())
needed = {}
for name, digest in manifest.items():
    if Path(name).is_absolute() or ".." in Path(name).parts:
        raise ValueError(name)
    if digest:
        needed.setdefault(digest, []).append(root / name)
root.mkdir()
for name, digest in manifest.items():
    if digest is None:
        (root / name).mkdir(parents=True, exist_ok=True)
for folder in (here.parent / "v020", here.parent / "header", here):
    for archive in sorted(folder.glob("evidence-*.zip" if folder == here else "mar39-*.zip")):
        with ZipFile(archive) as z:
            for member in z.infolist():
                if member.is_dir():
                    continue
                data = z.read(member)
                for path in needed.pop(sha256(data).hexdigest(), []):
                    path.write_bytes(data)
if needed:
    raise SystemExit(f"缺少 {len(needed)} 项内容，请检查原包与增量。")
for name, digest in manifest.items():
    if digest and sha256((root / name).read_bytes()).hexdigest() != digest:
        raise ValueError(name)
print(root, sum(bool(v) for v in manifest.values()), "files OK")
