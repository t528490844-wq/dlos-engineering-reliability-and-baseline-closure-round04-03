# -*- coding: utf-8 -*-
"""WP00：ROUND04-02 输入基线与证据冻结登记（只读）。"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
R02 = Path(r"C:\Users\SHAONVDEMENG\Desktop\DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-02")
JARVIS = Path(r"C:\Users\SHAONVDEMENG\Desktop\Jarvis")
OUT = ROOT / "evidence" / "wp00"
OUT.mkdir(parents=True, exist_ok=True)


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def git(*args: str, cwd: Path = JARVIS) -> str:
    return subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", check=True).stdout.strip()


def main() -> None:
    zip_path = R02 / "04-archive" / "DLOS-ENGINEERING-RELIABILITY-AND-BASELINE-CLOSURE-ROUND04-02.zip"
    sidecar = json.loads((R02 / "04-archive" / "EXTERNAL-ARCHIVE-IDENTITY.json").read_text(encoding="utf-8"))
    r02_manifest = json.loads((R02 / "MANIFEST.json").read_text(encoding="utf-8"))
    key_rels = [
        "config.toml", "launch.pyw", "app.py", "Jarvis.bat",
        "jarvis/__init__.py", "jarvis/config.py", "jarvis/server/app.py",
        "jarvis/core/audit.py", "jarvis/core/sovereign.py", "jarvis/core/comfy.py",
        "jarvis/core/reserve_flags.py", "jarvis/security/deps.py",
        "jarvis/ui/echo.js", "jarvis/ui/index.html",
        "tests/run_all.py", "tests/test_e2e.py", "tests/test_reserve.py", "tests/test_shapes.py",
        ".uishot/gate_on_verify.py", ".uishot/l4_probe.py", ".uishot/leak_soak.py",
        "ENGINEERING_RULES.md", "docs/曙光计划-数字生命承载环境总纲.md",
    ]
    key_files = {}
    for rel in key_rels:
        p = JARVIS / rel
        blob = git("show", f"HEAD:{rel}") if (JARVIS / ".git").is_dir() and rel in git("ls-files").splitlines() else None
        key_files[rel] = {
            "source_bytes": p.stat().st_size if p.is_file() else None,
            "source_sha256": sha(p) if p.is_file() else None,
            "head_blob_sha256": hashlib.sha256(blob.encode("utf-8")).hexdigest() if blob is not None else None,
            "tracked": blob is not None,
        }
    data_dir = Path(r"E:\Jarvis\data")
    data_state = {p.name: {"bytes": p.stat().st_size, "mtime": datetime.fromtimestamp(p.stat().st_mtime).isoformat(),
                           "sha256": sha(p) if p.is_file() else None}
                  for p in sorted(data_dir.iterdir()) if p.is_file()}
    env = {
        "python_executable": sys.executable,
        "python_version": sys.version.replace("\n", " "),
        "cache_tag": sys.implementation.cache_tag,
        "deps_dir": r"E:\0\pydeps",
        "dependent_modules": {},
    }
    for m in ("numpy", "cv2", "psutil", "websocket"):
        try:
            mod = __import__(m)
            env["dependent_modules"][m] = {"version": getattr(mod, "__version__", "n/a"),
                                           "file": getattr(mod, "__file__", "n/a")}
        except Exception as e:
            env["dependent_modules"][m] = {"error": f"{type(e).__name__}: {e}"}

    registry = {
        "schema": "dlos.round04-03.input-baseline-registry.v1",
        "captured_utc": datetime.now(timezone.utc).isoformat(),
        "owner_task_baseline": {
            "branch": git("branch", "--show-current"),
            "head": git("rev-parse", "HEAD"),
            "version_string": "0.35.8",
            "historical_tag": "v0.35.8",
            "historical_tag_commit": git("rev-list", "-n", "1", "v0.35.8"),
            "tracked_diff_bytes": len(git("diff").encode("utf-8")),
            "staged_diff_bytes": len(git("diff", "--cached").encode("utf-8")),
            "tracked_count": len(git("ls-files").splitlines()),
            "untracked_count": len(git("ls-files", "--others", "--exclude-standard").splitlines()),
        },
        "round04_02_input": {
            "entry": "本地交付包（Owner 在工作区提供；本轮不重新部署、不修改原包）",
            "directory": str(R02),
            "archive": str(zip_path),
            "archive_size_bytes": zip_path.stat().st_size,
            "archive_sha256": sha(zip_path),
            "external_identity": sidecar,
            "manifest_counts": r02_manifest["counts"],
            "manifest_self_sha256": sha(R02 / "MANIFEST.json"),
            "sha256sums_sha256": sha(R02 / "SHA256SUMS.txt"),
            "readme_sha256": sha(R02 / "README.md"),
            "regression_evidence_sha256": {
                "full-regression-run1.log": sha(R02 / "evidence/wp02/full-regression-run1.log"),
                "full-regression-run2.log": sha(R02 / "evidence/wp02/full-regression-run2.log"),
                "full-regression-run3.log": sha(R02 / "evidence/wp02/full-regression-run3.log"),
                "formal-gate-run1.log": sha(R02 / "evidence/wp03/formal-gate-run1.log"),
                "run2-startup-test.json": sha(R02 / "evidence/wp04/run2-startup-test.json"),
                "r402-short-leak.jsonl": sha(R02 / "evidence/wp05/r402-short-leak.jsonl"),
                "l4-probe.log": sha(R02 / "evidence/wp06/l4-probe.log"),
            },
        },
        "key_files": key_files,
        "runtime_environment": env,
        "original_audit_and_data_state": {
            "data_dir": str(data_dir),
            "files": data_state,
            "note": "只读登记；未重写、未删除、未重签任何原始审计记录。",
        },
        "four_scope_separation": {
            "A_owner_baseline": "master @ e0171d8 (0.35.8; tag v0.35.8 -> 6be35dc)",
            "B_developer_active_workspace": str(JARVIS),
            "C_independent_work_dir": str(ROOT),
            "D_historical_deliverables": str(R02) + " 及 Jarvis/deliver/**（只读）",
        },
    }
    p = OUT / "round04-02-input-registry.json"
    p.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "head": registry["owner_task_baseline"]["head"],
        "tracked_diff": registry["owner_task_baseline"]["tracked_diff_bytes"],
        "r02_zip_sha": registry["round04_02_input"]["archive_sha256"],
        "key_files_count": len(key_files),
        "data_files": len(data_state),
        "python": env["python_version"].split()[0], "cache_tag": env["cache_tag"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
