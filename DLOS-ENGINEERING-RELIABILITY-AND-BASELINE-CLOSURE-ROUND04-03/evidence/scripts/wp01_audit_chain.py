# -*- coding: utf-8 -*-
"""WP01：D-13 审计链第 104 行断点只读调查（严禁写入原审计文件）。"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
JARVIS = Path(r"C:\Users\SHAONVDEMENG\Desktop\Jarvis")
sys.path.insert(0, str(JARVIS))
from jarvis.core.audit import AuditLog, _canon  # noqa: E402
from jarvis.security import dpapi  # noqa: E402

SRC = Path(r"E:\Jarvis\data\audit.jsonl")
KEY = Path(r"E:\Jarvis\data\audit.key")
OUT = ROOT / "evidence" / "wp01"
OUT.mkdir(parents=True, exist_ok=True)
SNAP = OUT / "audit.jsonl.readonly-snapshot"
ENTROPY = b"jarvis-audit-key-v1"


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main() -> None:
    raw = SRC.read_bytes()
    SNAP.write_bytes(raw)
    os.chmod(SNAP, 0o444)
    st = SRC.stat()
    lines = raw.decode("utf-8").splitlines()
    objs = []
    parse_errors = []
    for i, ln in enumerate(lines, 1):
        try:
            objs.append((i, json.loads(ln)))
        except json.JSONDecodeError as e:
            parse_errors.append((i, str(e)))
            objs.append((i, None))

    key_raw = KEY.read_bytes()
    plain = dpapi.unprotect(key_raw, ENTROPY) if dpapi.available() else key_raw
    key = plain if plain and len(plain) == 32 else None

    prev = ""
    chain_errors = []
    checked = 0
    legacy = 0
    mac_mismatches = []
    for i, obj in objs:
        if obj is None:
            chain_errors.append({"line": i, "type": "json_decode_error"})
            continue
        mac = str(obj.get("mac") or "")
        if not mac:
            legacy += 1
            prev = ""
            continue
        if str(obj.get("prev") or "") != prev:
            chain_errors.append({"line": i, "type": "prev_break",
                                 "expected_prev": prev[:24], "actual_prev": str(obj.get("prev") or "")[:24],
                                 "actual_mac": mac[:24]})
            prev = mac  # 仅用于继续扫描后续是否还有断点
            continue
        expect = hmac.new(key, _canon(obj).encode("utf-8"), hashlib.sha256).hexdigest() if key else ""
        if not hmac.compare_digest(expect, mac):
            mac_mismatches.append(i)
            chain_errors.append({"line": i, "type": "mac_mismatch", "expected_mac": expect[:24], "actual_mac": mac[:24]})
        checked += 1
        prev = mac

    # 第 100-108 行详情与 timeseries
    window = []
    for i, obj in objs:
        if 98 <= i <= 110:
            window.append({
                "line": i, "ts": obj.get("ts") if obj else None,
                "request": obj.get("request") if obj else None,
                "action": obj.get("action") if obj else None,
                "status": obj.get("status") if obj else None,
                "detail": (obj.get("detail") if obj else None),
                "prev": (obj.get("prev") if obj else None),
                "mac": (obj.get("mac") if obj else None),
            })

    # 第 103 行 mac 是否在后续任意行作为 prev 出现（判断是否丢失/插入/换序）
    mac103 = next((o.get("mac") for i, o in objs if i == 103 and o), "")
    mac104 = next((o.get("mac") for i, o in objs if i == 104 and o), "")
    prev104 = next((o.get("prev") for i, o in objs if i == 104 and o), "")
    appear_as_prev = [i for i, o in objs if o and o.get("prev") == mac103 and mac103]
    appear_mac_elsewhere = [i for i, o in objs if o and o.get("mac") == mac104 and mac104]

    # 时间单调性与重复
    timestamps = [(i, o.get("ts")) for i, o in objs if o and o.get("ts")]
    nonmono = [(timestamps[k - 1], timestamps[k]) for k in range(1, len(timestamps))
               if str(timestamps[k][1]) < str(timestamps[k - 1][1])]
    from collections import Counter
    ts_counts = Counter(str(t) for _, t in timestamps)
    dup_ts = [(t, c) for t, c in ts_counts.items() if c > 1]

    # MAC 出现在其它文件中（备份搜查）
    report = {
        "schema": "dlos.round04-03.wp01-audit-chain.v1",
        "captured_local": datetime.now().astimezone().isoformat(),
        "source_file": str(SRC),
        "readonly_snapshot": str(SNAP),
        "snapshot_sha256": sha(SNAP),
        "source_sha256_matches_snapshot": sha(SRC) == sha(SNAP),
        "size_bytes": len(raw),
        "mtime": datetime.fromtimestamp(st.st_mtime).isoformat(),
        "line_count": len(lines),
        "json_record_count": sum(1 for _, o in objs if o is not None),
        "eol_format": "CRLF" if b"\r\n" in raw else "LF",
        "bom": raw.startswith(b"\xef\xbb\xbf"),
        "utf8_decodable": True,
        "parse_errors": parse_errors,
        "legacy_count": legacy,
        "checked_valid_count": checked,
        "key_sha256": sha(KEY),
        "key_dpapi_available": dpapi.available(),
        "key_plain_len": len(key) if key else None,
        "verify_api_result": AuditLog(str(SRC), str(KEY)).verify(),
        "chain_errors": chain_errors,
        "mac_mismatch_lines": mac_mismatches,
        "window_98_110": window,
        "line103_mac_appears_as_prev_at": appear_as_prev,
        "line104_mac_appears_at": appear_mac_elsewhere,
        "line103_mac": mac103,
        "line104_mac": mac104,
        "line104_prev": prev104,
        "timestamp_nonmonotonic": nonmono[:10],
        "timestamp_nonmonotonic_count": len(nonmono),
        "duplicate_timestamps": dup_ts[:10],
        "duplicate_timestamp_count": len(dup_ts),
    }
    p = OUT / "audit-chain-analysis.json"
    p.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "size_bytes": report["size_bytes"], "lines": report["line_count"],
        "eol": report["eol_format"], "bom": report["bom"],
        "verify": report["verify_api_result"], "chain_error_count": len(chain_errors),
        "first_three_errors": chain_errors[:3], "window_103_105": [w for w in window if 103 <= w["line"] <= 105],
        "mac103_as_prev": appear_as_prev, "mac104_elsewhere": appear_mac_elsewhere,
        "nonmono": len(nonmono), "dup_ts": len(dup_ts),
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
