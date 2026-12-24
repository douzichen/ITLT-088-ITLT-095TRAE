# -*- coding: utf-8 -*-
"""P7 G0 判重校验（只读，不写仓内任何文件）

输入：p6_hash_rename_map.json（822 条 old->new，P6 改名映射）
输出：p7_matrix.json（每组的 same_doc / 正文长度 / 占位标记 / 分类）

判定口径：
- base_stem = old_stem 去掉结尾的哈希段（6-10 位且含 a-f），即 .codebuddy 派生页的当前名
- same_doc：两边 frontmatter `source:` 的 basename 相同 => 是；不同或缺失 => 待人工
- 占位：正文含「当前未提取到可用正文。」或「当前文件类型无法稳定提取全文。」（与 audit 同口径）
- 分类：
    A_可合并    same_doc=是 且 归一化正文完全一致
    B_需回填    same_doc=是 且 正文不同（至少一边有实质内容）
    C_需人工    same_doc=待人工 / 页面缺失 / 同名多路径
    D_双空      same_doc=是 但两边正文均 <200 字符或均为占位
"""
import json
import re
import statistics
import sys
from datetime import datetime
from pathlib import Path

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

VAULT = Path(r"E:\Obsidian\高新、研发费用加计扣除仓")
MAP_FILE = Path(r"D:\桌面文件\2026赢科\p6_hash_rename_map.json")
OUT_FILE = Path(r"D:\桌面文件\2026赢科\p7_matrix.json")

HEX_TAIL = re.compile(r"^(?=.*[a-f])[0-9a-f]{6,10}$")
SEC_BODY = "## 四、正文内容"
PLACEHOLDER_MARKS = ("当前未提取到可用正文。", "当前文件类型无法稳定提取全文。")
NEAR_EMPTY = 200


def strip_hash(stem: str) -> str:
    parts = stem.rsplit("-", 1)
    if len(parts) == 2 and HEX_TAIL.match(parts[1]):
        return parts[0]
    return stem


def read_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return ""


def get_source(text: str) -> str:
    for key in ("source_path", "source"):
        m = re.search(rf"^{key}:\s*(.+)$", text, re.M)
        if m:
            v = m.group(1).strip().strip("\"'`")
            if v:
                return v
    m = re.search(r"原始文件路径[：:]\s*`([^`]+)`", text)
    return m.group(1).strip() if m else ""


def resolve_origin(text: str, max_depth: int = 3) -> str:
    """若 source 指向仓内 md（备份内容页），跟随指针追到原始文件"""
    cur = get_source(text)
    seen = set()
    for _ in range(max_depth):
        if not cur or not cur.lower().endswith(".md"):
            break
        p = Path(cur)
        if not p.exists() or str(p) in seen:
            break
        seen.add(str(p))
        nxt = get_source(read_text(p))
        if not nxt:
            break
        cur = nxt
    return cur


def extract_body(text: str) -> str:
    i = text.find(SEC_BODY)
    if i < 0:
        return ""
    start = i + len(SEC_BODY)
    j = text.find("\n## ", start)
    return text[start: j if j > 0 else len(text)].strip()


def norm(body: str) -> str:
    return re.sub(r"\s+", " ", body).strip()


def main():
    rename_map = json.loads(MAP_FILE.read_text(encoding="utf-8"))

    index = {}
    for p in VAULT.rglob("*.md"):
        index.setdefault(p.stem, []).append(p)

    items = []
    for old_stem, new_stem in rename_map.items():
        base_stem = strip_hash(old_stem)
        new_paths = index.get(new_stem, [])
        base_paths = index.get(base_stem, [])

        # base 页优先取 .codebuddy 下的派生页
        base_path = None
        if base_paths:
            cb = [p for p in base_paths if ".codebuddy" in p.parts]
            base_path = (cb or base_paths)[0]

        rec = {
            "old_stem": old_stem,
            "new_stem": new_stem,
            "base_stem": base_stem,
            "new_path": str(new_paths[0].relative_to(VAULT)) if new_paths else "",
            "base_path": str(base_path.relative_to(VAULT)) if base_path else "",
            "new_hits": len(new_paths),
            "base_hits": len(base_paths),
            "same_doc": "待人工",
            "src_new": "",
            "src_base": "",
            "len_new": 0,
            "len_base": 0,
            "ph_new": False,
            "ph_base": False,
            "trunc_new": False,
            "trunc_base": False,
            "norm_equal": False,
            "cls": "",
            "note": "",
        }

        notes = []
        if not new_paths:
            notes.append("新页缺失")
        if not base_paths:
            notes.append("基名页缺失")
        if len(new_paths) > 1:
            notes.append(f"新页同名 {len(new_paths)} 处")
        if len(base_paths) > 1:
            notes.append(f"基名页同名 {len(base_paths)} 处")

        body_new = body_base = ""
        if new_paths:
            t = read_text(new_paths[0])
            rec["src_new"] = resolve_origin(t)
            body_new = extract_body(t)
            rec["len_new"] = len(body_new)
            rec["ph_new"] = any(m in t for m in PLACEHOLDER_MARKS) or not body_new
            rec["trunc_new"] = "内容过长，已截断" in body_new
        if base_path:
            t = read_text(base_path)
            rec["src_base"] = resolve_origin(t)
            body_base = extract_body(t)
            rec["len_base"] = len(body_base)
            rec["ph_base"] = any(m in t for m in PLACEHOLDER_MARKS) or not body_base
            rec["trunc_base"] = "内容过长，已截断" in body_base

        if rec["src_new"] and rec["src_base"]:
            bn_new = Path(rec["src_new"]).name
            bn_base = Path(rec["src_base"]).name
            if bn_new == bn_base:
                rec["same_doc"] = "是"
                if Path(rec["src_new"]).as_posix() != Path(rec["src_base"]).as_posix():
                    rec["note"] = "同原始文件名、不同路径"
            else:
                rec["same_doc"] = "否"
                rec["note"] = f"原始文件不同：{bn_new} ≠ {bn_base}"
        elif rec["src_new"] or rec["src_base"]:
            notes.append("单边 source 缺失")

        n_new, n_base = norm(body_new), norm(body_base)
        rec["norm_equal"] = bool(n_new) and n_new == n_base

        both_empty = (
            rec["len_new"] < NEAR_EMPTY and rec["len_base"] < NEAR_EMPTY
        ) or (rec["ph_new"] and rec["ph_base"])

        if not new_paths or not base_path:
            rec["cls"] = "C_需人工"
        elif rec["same_doc"] != "是":
            rec["cls"] = "C_需人工"
        elif rec["norm_equal"]:
            rec["cls"] = "A_可合并"
        elif both_empty:
            rec["cls"] = "D_双空"
        else:
            rec["cls"] = "B_需回填"

        if notes:
            rec["note"] = "；".join(filter(None, [rec["note"]] + notes))
        items.append(rec)

    def median(vals):
        return int(statistics.median(vals)) if vals else 0

    stats = {
        "rename_map_total": len(rename_map),
        "groups": len(items),
        "A_可合并": sum(1 for x in items if x["cls"] == "A_可合并"),
        "B_需回填": sum(1 for x in items if x["cls"] == "B_需回填"),
        "C_需人工": sum(1 for x in items if x["cls"] == "C_需人工"),
        "D_双空": sum(1 for x in items if x["cls"] == "D_双空"),
        "same_doc_是": sum(1 for x in items if x["same_doc"] == "是"),
        "same_doc_否": sum(1 for x in items if x["same_doc"] == "否"),
        "same_doc_待人工": sum(1 for x in items if x["same_doc"] == "待人工"),
        "新页缺失": sum(1 for x in items if not x["new_path"]),
        "基名页缺失": sum(1 for x in items if not x["base_path"]),
        "新页厚": sum(1 for x in items if x["len_new"] > x["len_base"]),
        "基名页厚": sum(1 for x in items if x["len_base"] > x["len_new"]),
        "等长": sum(1 for x in items if x["len_new"] == x["len_base"]),
        "median_len_new": median([x["len_new"] for x in items]),
        "median_len_base": median([x["len_base"] for x in items]),
        "ph_new": sum(1 for x in items if x["ph_new"]),
        "ph_base": sum(1 for x in items if x["ph_base"]),
        "norm_equal": sum(1 for x in items if x["norm_equal"]),
        "trunc_any": sum(1 for x in items if x["trunc_new"] or x["trunc_base"]),
    }

    out = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "vault": str(VAULT),
        "mode": "read-only",
        "stats": stats,
        "items": items,
    }
    OUT_FILE.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    print(json.dumps(stats, ensure_ascii=False, indent=1))
    print(f"\n输出：{OUT_FILE}")


if __name__ == "__main__":
    main()
