"""ROUND04-03 static read-only consistency checks (no production writes).

Writes evidence/final-consistency-check.json only. Does not embed MANIFEST or ZIP hashes
to avoid circular hash dependencies.
"""
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
JARVIS = Path(r"C:\Users\SHAONVDEMENG\Desktop\Jarvis")
PROD_DATA = Path(r"E:\Jarvis\data")
EXPECTED_HEAD = "e0171d8d45b189ed1034cab2a69570ecee786b44"
EXPECTED_AUDIT = "8f196894d07862eeffced9ba7fb669e0759a1bc90710210b0000f4d34e49a970"
EXPECTED_KEY = "f8114254f9aa4249c2520acdde1797a24f81c90d506ceafec5eb9d3a31bd89e3"
EXPECTED_R402_ZIP = "e29c939cd53cfae72fe01a1d7109aadbde58bd28096e43565d8c1ef0b1f5192c"

REQUIRED_DOCS = [
    "README.md",
    *[f"D{i:02d}_{s}.md" for i, s in enumerate([
        "EXECUTIVE_SUMMARY",
        "BASELINE_IDENTITY_AND_EVIDENCE_FREEZE",
        "AUDIT_CHAIN_ROOT_CAUSE_INVESTIGATION",
        "TEST_DATA_ISOLATION_DESIGN",
        "L4_PURGE_AUTHORIZATION_DESIGN",
        "COMFYUI_SIX_SECURITY_FIX_DESIGN",
        "PRODUCTION_AUTH_CONFIGURATION_DESIGN",
        "STARTUP_SINGLE_INSTANCE_FIX_DESIGN",
        "TEST_ENVIRONMENT_AND_GATE_IDENTITY",
        "STABILITY_SAMPLER_AND_SOAK_TEST_DESIGN",
        "DEPENDENCY_AND_IMPLEMENTATION_SEQUENCE",
        "OWNER_AUTHORIZATION_MATRIX",
        "REGRESSION_AND_ACCEPTANCE_MATRIX",
        "ROLLBACK_AND_FAILURE_RECOVERY_PLAN",
        "RISK_AND_OPEN_ISSUES",
        "CROSS_DOCUMENT_CONSISTENCY_AUDIT",
    ], start=1)],
]


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def git(*args):
    return subprocess.run(["git", *args], cwd=str(JARVIS), capture_output=True, text=True,
                          encoding="utf-8", errors="replace").stdout.strip()


def main():
    checks = []

    def add(cid, ok, detail):
        checks.append({"id": cid, "status": "PASS" if ok else "FAIL", "detail": detail})

    # C-01 required documents
    missing = [d for d in REQUIRED_DOCS if not (ROOT / d).is_file()]
    add("C-01", not missing, {"required": len(REQUIRED_DOCS), "missing": missing})

    # C-02 no BOM, LF line endings in authored text deliverables (.md/.py/.svg)
    # JSON machine evidence is kept byte-immutable as generated (CRLF tolerated).
    bad_text = []
    for p in sorted(ROOT.rglob("*")):
        if not p.is_file() or p.suffix.lower() not in (".md", ".py", ".svg"):
            continue
        raw = p.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf") or b"\r\n" in raw:
            bad_text.append(str(p.relative_to(ROOT)).replace("\\", "/"))
    add("C-02", not bad_text, {"violations": bad_text,
                               "note": "JSON machine evidence frozen as generated (CRLF allowed)."})

    # C-03 source git identity and zero diff
    head = git("rev-parse", "HEAD")
    diff = git("diff", "--numstat")
    staged = git("diff", "--cached", "--numstat")
    add("C-03", head == EXPECTED_HEAD and not diff and not staged,
        {"head": head, "expected_head": EXPECTED_HEAD, "tracked_diff": diff, "staged_diff": staged})

    # C-04 protected production data unchanged
    audit_p = PROD_DATA / "audit.jsonl"
    key_p = PROD_DATA / "audit.key"
    cfg_p = JARVIS / "config.toml"
    wp00 = json.loads((ROOT / "evidence/wp00/round04-02-input-registry.json").read_text(encoding="utf-8"))
    data_entries = wp00["original_audit_and_data_state"]["files"]
    data_drift = []
    for name, rec in data_entries.items():
        p = PROD_DATA / name
        if not p.is_file() or sha256(p) != rec["sha256"]:
            data_drift.append(name)
    add("C-04", not data_drift and sha256(audit_p) == EXPECTED_AUDIT and sha256(key_p) == EXPECTED_KEY,
        {"data_file_count": len(data_entries), "drift": data_drift,
         "audit_sha256": sha256(audit_p), "audit_key_sha256": sha256(key_p)})

    # C-05 config.toml unchanged
    cfg_exp = wp00["key_files"]["config.toml"]["source_sha256"]
    add("C-05", sha256(cfg_p) == cfg_exp, {"actual": sha256(cfg_p), "expected": cfg_exp})

    # C-06 WP01 readonly snapshot intact
    snap = ROOT / "evidence/wp01/audit.jsonl.readonly-snapshot"
    wp01 = json.loads((ROOT / "evidence/wp01/audit-chain-analysis.json").read_text(encoding="utf-8"))
    add("C-06", snap.is_file() and sha256(snap) == wp01["snapshot_sha256"] == EXPECTED_AUDIT,
        {"snapshot_sha256": sha256(snap) if snap.is_file() else None,
         "expected": wp01["snapshot_sha256"]})

    # C-07 ROUND04-02 input ZIP unchanged
    r402_zip = Path(wp00["round04_02_input"]["archive"])
    add("C-07", r402_zip.is_file() and sha256(r402_zip) == EXPECTED_R402_ZIP,
        {"path": str(r402_zip), "sha256": sha256(r402_zip) if r402_zip.is_file() else None})

    # C-08 evidence index consistency
    idx_p = ROOT / "evidence/INDEX.json"
    idx = json.loads(idx_p.read_text(encoding="utf-8"))
    idx_drift = []
    for rel, rec in idx["files"].items():
        p = ROOT / rel
        if rec.get("sha256") is None:
            continue
        if not p.is_file() or sha256(p) != rec["sha256"]:
            idx_drift.append(rel)
    add("C-08", not idx_drift, {"indexed": len(idx["files"]), "drift": idx_drift})

    # C-09 authorization boundary strings present
    all_docs = "\n".join((ROOT / d).read_text(encoding="utf-8") for d in REQUIRED_DOCS)
    boundary_tokens = ["AUTH-04A", "AUTH-04B", "AUTH-04C", "NOT_VERIFIABLE", "NOT_EXECUTED",
                       "BLOCKED", "ROUND04-03-DELIVERY: PASS"]
    missing_tokens = [t for t in boundary_tokens if t not in all_docs]
    add("C-09", not missing_tokens, {"missing_tokens": missing_tokens})

    # C-10 diagrams and test-design present
    aux = ["diagrams/D13-AUDIT-CHAIN-BREAK.svg",
           "diagrams/WP03-L4-PURGE-AUTHORIZATION-SEQUENCE.svg",
           "diagrams/WP09-DEPENDENCY-GRAPH.svg",
           "test-design/WP01-AUDIT-CHAIN-CHECK-CASES.md",
           "test-design/WP02-ISOLATION-PREFLIGHT-CASES.md",
           "test-design/WP03-L4-PURGE-AUTHORIZATION-TEST-MATRIX.md",
           "test-design/WP04-COMFYUI-SIX-FIX-CASES.md",
           "test-design/WP06-SINGLE-INSTANCE-CASES.md",
           "test-design/WP08-SAMPLER-AND-SOAK-CASES.md"]
    missing_aux = [a for a in aux if not (ROOT / a).is_file()]
    add("C-10", not missing_aux, {"required": len(aux), "missing": missing_aux})

    out = {
        "schema": "dlos.round04-03.final-consistency-check.v1",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "root": str(ROOT),
        "checks_total": len(checks),
        "checks_passed": sum(1 for c in checks if c["status"] == "PASS"),
        "checks_failed": sum(1 for c in checks if c["status"] == "FAIL"),
        "all_ok": all(c["status"] == "PASS" for c in checks),
        "scope_note": "Static and read-only source checks only; SHA256SUMS/MANIFEST/ZIP integrity is verified separately by verify_package.py.",
        "checks": checks,
    }
    target = ROOT / "evidence/final-consistency-check.json"
    target.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"all_ok": out["all_ok"], "passed": out["checks_passed"],
                      "total": out["checks_total"], "failed": [c["id"] for c in checks if c["status"] != "PASS"]},
                     ensure_ascii=False))
    return 0 if out["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
