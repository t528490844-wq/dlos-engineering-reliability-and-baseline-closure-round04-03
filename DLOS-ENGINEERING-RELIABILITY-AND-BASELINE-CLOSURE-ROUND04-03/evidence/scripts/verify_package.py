"""Independent verification of ROUND04-03 sealed package (read-only).

Checks SHA256SUMS, MANIFEST, PACKAGE.zip CRC/members/per-file SHA, external identity
and read-only source/data fingerprints.
"""
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
JARVIS = Path(r"C:\Users\SHAONVDEMENG\Desktop\Jarvis")
EXPECTED_HEAD = "e0171d8d45b189ed1034cab2a69570ecee786b44"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    checks = []

    def add(cid, ok, detail):
        checks.append({"id": cid, "status": "PASS" if ok else "FAIL", "detail": detail})

    sums_p = ROOT / "SHA256SUMS"
    man_p = ROOT / "MANIFEST"
    zip_p = ROOT / "PACKAGE.zip"
    sidecar_p = ROOT / "PACKAGE.zip.sha256"
    ext_p = ROOT / "EXTERNAL-PACKAGE-IDENTITY.json"

    # V-01 SHA256SUMS every line
    bad = []
    sums = {}
    for line in sums_p.read_text(encoding="utf-8").splitlines():
        digest, rel = line.split("  ", 1)
        sums[rel] = digest
        p = ROOT / rel
        if not p.is_file() or sha256(p) != digest:
            bad.append(rel)
    add("V-01", not bad, {"entries": len(sums), "mismatches": bad})

    # V-02 MANIFEST entries (excluding self and ZIP external)
    man = json.loads(man_p.read_text(encoding="utf-8"))
    m_bad = []
    for rel, rec in man["files"].items():
        if rec.get("sha256") is None:
            continue
        p = ROOT / rel
        if not p.is_file() or sha256(p) != rec["sha256"] or p.stat().st_size != rec["bytes"]:
            m_bad.append(rel)
    add("V-02", not m_bad and man["files"]["MANIFEST"].get("sha256") is None,
        {"entries": len(man["files"]), "mismatches": m_bad,
         "manifest_self_null": man["files"]["MANIFEST"].get("sha256") is None})

    # V-03 SHA256SUMS vs MANIFEST agreement
    common = set(sums) & set(man["files"])
    disagree = [r for r in common if man["files"][r].get("sha256") != sums[r]]
    add("V-03", set(sums) == common and not disagree,
        {"sums_only": sorted(set(sums) - common), "manifest_only_hashed": len(man["files"]) - len(common),
         "disagree": disagree})

    # V-04 ZIP CRC and member list
    with zipfile.ZipFile(zip_p, "r") as zf:
        crc = zf.testzip()
        names = zf.namelist()
        dirs = [n for n in names if n.endswith("/")]
        expected = set(man["files"])
        m_diff = sorted(expected ^ set(names))
        per_bad = [n for n in names if man["files"][n].get("sha256") is not None
                   and sha256_bytes(zf.read(n)) != man["files"][n]["sha256"]]
        manifest_in_zip_ok = sha256_bytes(zf.read("MANIFEST")) == sha256(man_p)
        uncompressed = sum(i.file_size for i in zf.infolist())
    add("V-04", crc is None and not dirs and not m_diff and not per_bad and manifest_in_zip_ok,
        {"crc_testzip": crc, "members": len(names), "dir_entries": len(dirs),
         "member_diff": m_diff, "per_member_sha_mismatch": per_bad,
         "manifest_in_zip_matches_disk": manifest_in_zip_ok,
         "uncompressed_total_bytes": uncompressed})

    # V-05 external identity (ZIP SHA outside ZIP)
    ext = json.loads(ext_p.read_text(encoding="utf-8"))
    sidecar = sidecar_p.read_text(encoding="utf-8").strip()
    z_sha = sha256(zip_p)
    ok5 = (z_sha == ext["archive_sha256"] == sidecar.split("  ")[0]
           and zip_p.stat().st_size == ext["archive_size_bytes"]
           and len(names) == ext["member_count"] == ext["manifest_entry_count"]
           and uncompressed == ext["uncompressed_total_bytes"]
           and man["package_zip"]["sha256"] is None)
    add("V-05", ok5, {"archive_size": zip_p.stat().st_size, "archive_sha256": z_sha,
                      "members": len(names), "uncompressed": uncompressed})

    # V-06 source repo and protected data unchanged
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(JARVIS), capture_output=True,
                          text=True, encoding="utf-8").stdout.strip()
    diff = subprocess.run(["git", "diff", "--numstat"], cwd=str(JARVIS), capture_output=True,
                          text=True, encoding="utf-8").stdout.strip()
    staged = subprocess.run(["git", "diff", "--cached", "--numstat"], cwd=str(JARVIS),
                            capture_output=True, text=True, encoding="utf-8").stdout.strip()
    audit = sha256(Path(r"E:\Jarvis\data\audit.jsonl"))
    key = sha256(Path(r"E:\Jarvis\data\audit.key"))
    ok6 = (head == EXPECTED_HEAD and not diff and not staged
           and audit == "8f196894d07862eeffced9ba7fb669e0759a1bc90710210b0000f4d34e49a970"
           and key == "f8114254f9aa4249c2520acdde1797a24f81c90d506ceafec5eb9d3a31bd89e3")
    add("V-06", ok6, {"head": head, "tracked_diff": diff, "staged_diff": staged,
                      "audit_sha256": audit, "audit_key_sha256": key})

    out = {
        "schema": "dlos.round04-03.package-verification.v1",
        "checks_total": len(checks),
        "checks_passed": sum(1 for c in checks if c["status"] == "PASS"),
        "all_ok": all(c["status"] == "PASS" for c in checks),
        "checks": checks,
    }
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if out["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
