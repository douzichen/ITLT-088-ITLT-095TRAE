# -*- coding: utf-8 -*-
"""每日追加文件增量四重判定（SKILL 6.1）：
新增 = 路径不在台账；更新 = size 或 last_write_time(秒级) 与台账不一致；其余 = 无变化。
隐藏/备份目录（任意层级 .codebuddy/.meta/.obsidian/__pycache__）一律跳过。
输出：新增 N / 更新 M / 无变化 K，并打印需要处理的文件明细（含分类）。
"""
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

PROJECT_DIR = Path(r"D:\桌面文件\2026赢科")
sys.path.insert(0, str(PROJECT_DIR))

from scan_new_files import (  # noqa: E402
    SKIP_EXTS,
    SKIP_NAME_KEYWORDS,
    TIME_FORMAT,
    VAULT_ROOT,
    load_ledger,
    normalize_path,
    resolve_material_context,
)

HIDDEN_PARTS = {".codebuddy", ".meta", ".obsidian", "__pycache__"}
APPEND_DIR_NAME = "每日追加文件"


def sha256_text(p: Path) -> str:
    return hashlib.sha256(p.read_text(encoding="utf-8").encode("utf-8")).hexdigest()


def is_hidden(rel_parts) -> bool:
    return any(part in HIDDEN_PARTS or part.startswith(".") for part in rel_parts)


def build_vault_note_index() -> dict:
    """全仓 md 文件名 stem -> 相对路径（排除任意层级隐藏/备份目录），用于验证内容页真实存在。"""
    idx = {}
    for path in VAULT_ROOT.rglob("*.md"):
        rel_parts = path.relative_to(VAULT_ROOT).parts
        if any(p in HIDDEN_PARTS or p.startswith(".") for p in rel_parts):
            continue
        idx.setdefault(path.stem, str(path.relative_to(VAULT_ROOT)))
    return idx


def main() -> None:
    ledger = load_ledger()
    tracked = {normalize_path(e["path"]): e for e in ledger.get("files", []) if isinstance(e, dict) and e.get("path")}

    news, updates, unchanged, missing = [], [], [], []

    # 企业项目目录 = 总仓下含 每日追加文件 的目录
    project_roots = [
        d for d in sorted(VAULT_ROOT.iterdir())
        if d.is_dir() and (d / APPEND_DIR_NAME).exists()
    ]
    print(f"ENTERPRISE_PROJECTS={[d.name for d in project_roots]}")

    for root in project_roots:
        project_name = root.name
        append_dir = root / APPEND_DIR_NAME
        for path in sorted(append_dir.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(append_dir)
            if is_hidden(rel.parts):
                continue
            if path.suffix.lower() in SKIP_EXTS:
                continue
            if any(k in path.name for k in SKIP_NAME_KEYWORDS):
                continue

            full = normalize_path(path)
            stat = path.stat()
            size = stat.st_size
            mtime = datetime.fromtimestamp(stat.st_mtime).strftime(TIME_FORMAT)

            entry = tracked.get(full)
            if entry is None:
                ctx = resolve_material_context(project_name, Path(APPEND_DIR_NAME) / rel)
                news.append({**ctx, "path": full, "rel": str(rel), "name": path.name,
                             "size": size, "mtime": mtime})
                continue
            if size != entry.get("size") or mtime != entry.get("last_write_time"):
                ctx = resolve_material_context(project_name, Path(APPEND_DIR_NAME) / rel)
                updates.append({**ctx, "path": full, "rel": str(rel), "name": path.name,
                                "size": size, "mtime": mtime,
                                "ledger_size": entry.get("size"),
                                "ledger_mtime": entry.get("last_write_time"),
                                "content_note": entry.get("content_note")})
            else:
                unchanged.append((full, entry))

    # 台账中登记但磁盘缺失（仅提示）
    for root in project_roots:
        for e in ledger.get("files", []):
            if not isinstance(e, dict):
                continue
            if root.name not in normalize_path(e.get("path", "")):
                continue
            if not Path(e["path"]).exists():
                missing.append(e["path"])

    print(f"新增={len(news)} 更新={len(updates)} 无变化={len(unchanged)} 台账缺失={len(missing)}")
    print(f"合计扫描有效文件={len(news)+len(updates)+len(unchanged)}")

    if news:
        print("\n--- 新增 ---")
        for n in news:
            print(f"NEW|{n['material_scope']}|{n['scope_match_type']}|{n['company']}|{n['rel']}")
    if updates:
        print("\n--- 更新 ---")
        for u in updates:
            print(f"UPD|{u['material_scope']}|{u['scope_match_type']}|{u['company']}|{u['rel']}|ledger({u['ledger_size']},{u['ledger_mtime']})->now({u['size']},{u['mtime']})|note={u['content_note']}")
    if unchanged:
        note_idx = build_vault_note_index()
        print("\n--- 已完整归档明细（已入台账且无变化，不重复建卡） ---")
        for full, entry in unchanged:
            cn = (entry.get("content_note") or "").strip()
            stem = cn[:-3] if cn.lower().endswith(".md") else cn
            mark = "内容页存在" if (stem and stem in note_idx) else "内容页缺失待核查"
            print(f"{Path(full).name} | {entry.get('material_scope')} | {entry.get('scope_match_type')} | {entry.get('company') or '-'} | 处理于 {entry.get('processed_at')} | {cn or '无内容页登记'}（{mark}）")
    if missing:
        print("\n--- 台账缺失 ---")
        for m in missing[:20]:
            print(f"MISS|{m}")


if __name__ == "__main__":
    main()
