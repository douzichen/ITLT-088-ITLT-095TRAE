# -*- coding: utf-8 -*-
"""增量巡检收尾：备份台账后刷新 last_successful_run_at（无新增/更新时使用）。
备份名：processed-files.json.bak_incremental_<yyyymmdd>b（冲突自动递增）。
"""
import json
import shutil
from datetime import datetime
from pathlib import Path

LEDGER = Path(r"E:\Obsidian\高新、研发费用加计扣除仓\.meta\processed-files.json")
META = LEDGER.parent


def main() -> None:
    raw = LEDGER.read_text(encoding="utf-8")
    data = json.loads(raw)

    stamp = datetime.now().strftime("%Y%m%d")
    bak = META / f"processed-files.json.bak_incremental_{stamp}b"
    seq = 1
    while bak.exists():
        seq += 1
        bak = META / f"processed-files.json.bak_incremental_{stamp}b{seq}"
    shutil.copy2(LEDGER, bak)
    print(f"BACKUP={bak.name} size={bak.stat().st_size}")

    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    old = data.get("last_successful_run_at")
    data["last_successful_run_at"] = now
    LEDGER.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"last_successful_run_at: {old} -> {now}")

    # 回读校验
    check = json.loads(LEDGER.read_text(encoding="utf-8"))
    assert check["last_successful_run_at"] == now
    assert len(check.get("files", [])) == len(data.get("files", []))
    print(f"VERIFY_OK records={len(check.get('files', []))}")


if __name__ == "__main__":
    main()
