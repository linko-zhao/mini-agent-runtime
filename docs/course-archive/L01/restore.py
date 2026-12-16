"""Check sealed L01 evidence and restore one run into an empty external directory."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile


def restore(layer, destination, receipt_dirs):
    receipt = receipt_dirs[layer]
    subprocess.run(["sha256sum", "--quiet", "-c", "SHA256SUMS"], cwd=receipt, check=True)

    if layer in ("v010", "v020"):
        archives = (
            [receipt / "evidence.zip", *sorted(receipt.glob("screenshots-*.zip"))]
            if layer == "v010"
            else sorted(receipt.glob("mar39-*.zip"))
        )
        for archive in archives:
            with ZipFile(archive) as evidence:
                evidence.extractall(destination)
        run_name = "mar-20261214" if layer == "v010" else "mar39"
        run = destination / run_name
        print(run, sum(path.is_file() for path in destination.rglob("*")), "files restored")
        return

    with TemporaryDirectory(prefix="mar-l01-") as temporary:
        layout = Path(temporary)
        (layout / "v020").symlink_to(receipt_dirs["v020"], target_is_directory=True)
        if layer == "v030":
            (layout / "header").symlink_to(receipt_dirs["header"], target_is_directory=True)
        stage = layout / layer
        stage.mkdir()
        # The sealed scripts resolve __file__, so run a temporary copy in the old layout.
        copyfile(receipt / "restore.py", stage / "restore.py")
        (stage / "mar39.json").symlink_to(receipt / "mar39.json")
        pattern = "evidence-*.zip" if layer == "v030" else "mar39-*.zip"
        for archive in receipt.glob(pattern):
            (stage / archive.name).symlink_to(archive)
        subprocess.run([sys.executable, str(stage / "restore.py"), str(destination)], check=True)

    if layer == "v030":
        run_file = receipt / "run.json"
        record = json.loads(run_file.read_text())
        page = next(page for page in record["pages"] if page["pageId"] == record["pageId"])
        recovered = destination / record["runId"]
        for relative, original in (
            ("run.json", run_file),
            (page["html"]["path"], receipt / "MAR-L01-LDS-0.3.0.html"),
        ):
            actual_digest = sha256((recovered / relative).read_bytes()).digest()
            if actual_digest != sha256(original.read_bytes()).digest():
                raise ValueError(f"Restored file differs from sealed v030 receipt: {relative}")


def main():
    archive = Path(__file__).resolve().parent
    root = archive.parents[2]
    receipt_dirs = {
        "v010": archive / "lds-0.1.0",
        "v020": archive / "lds-0.2.0/v020",
        "header": archive / "iterations/header",
        "v030": root / "docs/acceptance/L01/v030",
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("layer", choices=receipt_dirs)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    destination = args.destination.resolve()
    if destination.is_relative_to(root) or not destination.is_dir() or any(destination.iterdir()):
        parser.error("destination must be an existing empty directory outside the checkout")
    restore(args.layer, destination, receipt_dirs)


if __name__ == "__main__":
    main()
