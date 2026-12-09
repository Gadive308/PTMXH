"""Assemble and verify a clean, unpublished application directory."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
LIST = ROOT / "scripts/release-files.txt"
MANIFEST = "release-sha256.json"


def checksum(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def selected():
    names = set(LIST.read_text(encoding="utf-8").splitlines())
    build = ROOT / "frontend/dist"
    vite = json.loads((build / ".vite/manifest.json").read_text(encoding="utf-8"))
    if not vite.get("index.html", {}).get("isEntry"):
        raise ValueError("Build the production frontend before preparing a release.")
    for chunk in vite.values():
        for asset in [chunk["file"], *chunk.get("css", []), *chunk.get("assets", [])]:
            if not re.fullmatch(r"assets/[\w.-]+\.(js|css|svg|woff2?)", asset):
                raise ValueError(f"Unexpected Vite output: {asset}")
            names.add("frontend/dist/" + asset)
    return sorted(names)


def verify(directory):
    manifest = json.loads((directory / MANIFEST).read_text(encoding="utf-8"))
    files = {p.relative_to(directory).as_posix(): p for p in directory.rglob("*") if p.is_file()}
    if set(files) != set(selected()) | {MANIFEST} or set(manifest) != set(selected()):
        raise ValueError("Release inventory differs from the allowlist")
    for name, value in manifest.items():
        if checksum(files[name]) != value or checksum(ROOT / name) != value:
            raise ValueError(f"Release file differs: {name}")
    return len(files), sum(p.stat().st_size for p in files.values())


def prepare(target):
    if target.exists():
        raise FileExistsError(f"Destination already exists: {target}. Choose a new staging directory.")
    with TemporaryDirectory(dir=target.parent, prefix=".vnbizgraph-stage-") as temp:
        stage = Path(temp) / "app"
        stage.mkdir()
        manifest = {}
        for name in selected():
            src = (ROOT / name).resolve(strict=True)
            if src != ROOT / name or not src.is_relative_to(ROOT) or not src.is_file():
                raise ValueError(f"Invalid release source: {name}")
            dest = stage / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dest)
            manifest[name] = checksum(src)
        (stage / MANIFEST).write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        count, size = verify(stage)
        stage.rename(target)
    return count, size


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT.with_name(ROOT.name + "-release"))
    parser.add_argument("--verify-only", action="store_true")
    args = parser.parse_args()
    directory = args.output.resolve()
    count, size = verify(directory) if args.verify_only else prepare(directory)
    print(f"{directory}: {count} files, {size} bytes")
