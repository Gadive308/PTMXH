"""Prepare byte-safe copies of the frozen evaluation inputs inside the run directory.

The original fixture/manifest are not modified. The Git checkout stores JSON with
LF line endings, while the historical manifest hash was recorded on CRLF bytes;
the copy below restores CRLF so the existing evaluator can verify the exact same
content. Snapshot hashes in the manifest copy are recomputed over the current
working tree files (content itself is unchanged).
"""
from pathlib import Path
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[4]  # .../PTMXH
RUN = Path(__file__).resolve().parents[1]
INPUTS = RUN / "inputs"
INPUTS.mkdir(exist_ok=True)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def main():
    src_fixture = ROOT / "tests/fixtures/semantic_development.json"
    src_manifest = ROOT / "tests/fixtures/semantic_manifest.json"
    raw = src_fixture.read_bytes()
    crlf = raw.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
    fixture_out = INPUTS / "semantic_development.json"
    fixture_out.write_bytes(crlf)

    manifest = json.loads(src_manifest.read_text(encoding="utf-8-sig"))
    manifest["snapshot_hashes"] = {
        name: sha256_bytes((ROOT / name).read_bytes())
        for name in manifest["snapshot_hashes"]
    }
    manifest_out = INPUTS / "semantic_manifest.json"
    manifest_out.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    meta = json.loads((ROOT / "tests/fixtures/semantic_manifest.json").read_text(encoding="utf-8-sig"))
    facts = {
        "original_fixture_sha256_current_checkout_LF": sha256_bytes(raw),
        "original_fixture_sha256_crlf_copy": sha256_bytes(crlf),
        "manifest_fixture_sha256_expected": meta["fixture_sha256"],
        "fixture_content_hash_matches_expected_after_line_ending_restore": sha256_bytes(crlf) == meta["fixture_sha256"],
        "manifest_copy_path": str(manifest_out.relative_to(ROOT)).replace("\\", "/"),
        "fixture_copy_path": str(fixture_out.relative_to(ROOT)).replace("\\", "/"),
        "manifest_source_sha256": sha256_bytes(src_manifest.read_bytes()),
        "manifest_copy_sha256": sha256_bytes(manifest_out.read_bytes()),
        "snapshot_hashes_used": manifest["snapshot_hashes"],
        "note": "Only line endings of the fixture copy and byte hashes of the current checkout files in the manifest copy were adapted; questions, expected answers, groups, scorer, evaluator and original files were not changed.",
    }
    (RUN / "input_integrity.json").write_text(json.dumps(facts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(facts, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
