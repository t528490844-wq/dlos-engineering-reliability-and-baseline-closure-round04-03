"""Build strict-DAG SHA256SUMS, MANIFEST, PACKAGE.zip and external identity.

DAG order:
  content files -> SHA256SUMS -> MANIFEST (self sha256=null) -> PACKAGE.zip
  -> PACKAGE.zip.sha256 + EXTERNAL-PACKAGE-IDENTITY.json (outside ZIP only)
"""
import hashlib
import json
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXCLUDED_TOP = {"SHA256SUMS", "MANIFEST", "PACKAGE.zip", "PACKAGE.zip.sha256",
                "EXTERNAL-PACKAGE-IDENTITY.json"}
ZIP_NAME = "PACKAGE.zip"
FIXED_DT = (1980, 1, 1, 0, 0, 0)


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def inventory():
    items = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel in EXCLUDED_TOP or "__pycache__" in rel:
            continue
        items.append((rel, p))
    return items


def main():
    items = inventory()

    # Step 1: SHA256SUMS over all content files (excludes SHA256SUMS, MANIFEST, ZIP, external identity)
    sums_lines = [f"{sha256(p)}  {rel}" for rel, p in items]
    (ROOT / "SHA256SUMS").write_text("\n".join(sums_lines) + "\n", encoding="utf-8", newline="\n")

    # Step 2: MANIFEST including SHA256SUMS hash; self hash null
    entries = {}
    for rel, p in items:
        entries[rel] = {"bytes": p.stat().st_size, "sha256": sha256(p)}
    sums_p = ROOT / "SHA256SUMS"
    entries["SHA256SUMS"] = {"bytes": sums_p.stat().st_size, "sha256": sha256(sums_p)}
    entries["MANIFEST"] = {"bytes": None, "sha256": None, "self_reference": True,
                           "note": "Generated after SHA256SUMS; cannot contain its own hash."}
    manifest = {
        "schema": "dlos.round04-03.delivery-manifest.v1",
        "task_id": "DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-03",
        "baseline_head": "e0171d8d45b189ed1034cab2a69570ecee786b44",
        "baseline_version": "0.35.8",
        "baseline_tag": "v0.35.8 -> 6be35dc0552ed5daf01a59b7eec2023b00fc3d7f",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "dag_order": ["content", "SHA256SUMS", "MANIFEST", "PACKAGE.zip", "external identity"],
        "entry_count": len(entries),
        "package_zip": {
            "name": ZIP_NAME,
            "sha256": None,
            "note": "ZIP整包SHA仅记录在 PACKAGE.zip.sha256 与 EXTERNAL-PACKAGE-IDENTITY.json，避免自引用环路。",
            "external_identity": "EXTERNAL-PACKAGE-IDENTITY.json",
            "external_sidecar": "PACKAGE.zip.sha256",
        },
        "delivery_status": "ROUND04-03-DELIVERY: PASS",
        "status_scope": "仅表示本轮只读调查、整改设计与授权申请包交付完整且内部一致；不代表生产修复实施或阶段整体PASS。",
        "files": entries,
    }
    (ROOT / "MANIFEST").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
                                   encoding="utf-8", newline="\n")

    # Step 3: ZIP over all files listed in MANIFEST (0 directory entries, deterministic timestamps)
    zip_path = ROOT / ZIP_NAME
    manifest_paths = sorted(k for k in entries if k != "MANIFEST")
    manifest_paths.append("MANIFEST")
    manifest_paths.sort()
    uncompressed = 0
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for rel in manifest_paths:
            p = ROOT / rel
            zi = zipfile.ZipInfo(rel, date_time=FIXED_DT)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            data = p.read_bytes()
            zf.writestr(zi, data)
            uncompressed += len(data)
    with zipfile.ZipFile(zip_path, "r") as zf:
        assert zf.testzip() is None, "ZIP CRC failure"
        members = zf.namelist()
    assert len(members) == len(manifest_paths) and set(members) == set(manifest_paths)
    assert all(not m.endswith("/") for m in members)

    zip_sha = sha256(zip_path)
    zip_size = zip_path.stat().st_size
    (ROOT / "PACKAGE.zip.sha256").write_text(f"{zip_sha}  {ZIP_NAME}\n", encoding="utf-8", newline="\n")
    external = {
        "schema": "dlos.round04-03.external-archive-identity.v1",
        "task_id": "DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-03",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "archive_name": ZIP_NAME,
        "archive_size_bytes": zip_size,
        "archive_sha256": zip_sha,
        "member_count": len(members),
        "directory_entry_count": 0,
        "uncompressed_total_bytes": uncompressed,
        "crc_testzip": "PASS",
        "self_reference": False,
        "excluded_from_zip": ["PACKAGE.zip", "PACKAGE.zip.sha256", "EXTERNAL-PACKAGE-IDENTITY.json"],
        "manifest_entry_count": len(entries),
        "sha256sums_entry_count": len(sums_lines),
        "note": "整包SHA仅记录于ZIP外部；内部MANIFEST声明 self_reference=true 且 sha256=null。",
    }
    (ROOT / "EXTERNAL-PACKAGE-IDENTITY.json").write_text(
        json.dumps(external, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"zip_size": zip_size, "zip_sha256": zip_sha,
                      "members": len(members), "uncompressed": uncompressed,
                      "manifest_entries": len(entries), "sha256sums_entries": len(sums_lines)},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
