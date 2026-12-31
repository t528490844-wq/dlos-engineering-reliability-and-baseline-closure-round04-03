"""Generate evidence/INDEX.json (strict DAG: self and post-index output have sha256=null)."""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EVID = ROOT / "evidence"
POST_INDEX = "evidence/final-consistency-check.json"


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    files = {}
    for p in sorted(EVID.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(ROOT).as_posix()
        if rel == "evidence/INDEX.json":
            files[rel] = {"bytes": p.stat().st_size, "sha256": None,
                          "self_reference": True}
        elif rel == POST_INDEX:
            files[rel] = {"bytes": None, "sha256": None,
                          "generated_after_index": True,
                          "note": "Produced by final_consistency_check.py after INDEX.json; hash is maintained by MANIFEST."}
        else:
            files[rel] = {"bytes": p.stat().st_size, "sha256": sha256(p)}
    out = {
        "schema": "dlos.round04-03.evidence-index.v1",
        "scope": "All files under evidence/",
        "file_count": len(files),
        "dag_note": "INDEX.json self hash and final-consistency-check.json (generated after index) are null here; their final hashes are recorded in MANIFEST.",
        "files": files,
    }
    target = EVID / "INDEX.json"
    target.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"file_count": len(files), "hashed": sum(1 for v in files.values() if v["sha256"])},
                     ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
