# -*- coding: utf-8 -*-
"""回写本次增量更新（9 个文件）的台账记录并刷新 last_successful_run_at。"""
import hashlib
import json
import shutil
from datetime import datetime
from pathlib import Path

LEDGER = Path(r"E:\Obsidian\高新、研发费用加计扣除仓\.meta\processed-files.json")
TF = "%Y-%m-%d %H:%M:%S"

updates = [
    "关于赢科研发人员借调安驾开票方案可行性分析与税务风险.md",
    "2026.08.06研发活动认定标准与加计扣除合规指引【重要】.md",
    "2026.08.26新版增值税申报表改革与填报指引.md",
    "2026.08.26电子税务局功能升级与办税指引.md",
    "2026.11.06代扣代缴自然人增值税管理办法.md",
    "2026.11.06代扣代缴自然人增值税管理办法9大高频问题解答.md",
    "2026.11.06增值税法十大核心规则速记.md",
    "2026.11.06增值税法配套政策官方解读汇编.md",
    "2026.11.06研发费用十口径合规管理白皮书.md",
]

d = json.loads(LEDGER.read_text(encoding="utf-8-sig"))
now = datetime.now().strftime(TF)
fixed = 0
for e in d["files"]:
    name = e.get("name")
    if name not in updates:
        continue
    if "每日追加文件" not in e.get("path", ""):
        continue  # 起步搭建区同名文件不属本次增量范围
    p = Path(e["path"])
    if not p.exists():
        print("MISSING", name)
        continue
    raw = p.read_text(encoding="utf-8")
    stat = p.stat()
    e["size"] = stat.st_size
    e["last_write_time"] = datetime.fromtimestamp(stat.st_mtime).strftime(TF)
    e["processed_at"] = now
    e["content_hash"] = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    fixed += 1
    print("UPD", name[:46], "size=", e["size"], "mtime=", e["last_write_time"], "hash=", e["content_hash"][:12])

assert fixed == 9, "expected 9, got %d" % fixed
d["last_successful_run_at"] = now

bak = LEDGER.with_suffix(".json.bak_incremental_20261111b")
shutil.copy2(LEDGER, bak)
LEDGER.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
print("ledger saved, backup ->", bak.name)
print("last_successful_run_at ->", d["last_successful_run_at"])
