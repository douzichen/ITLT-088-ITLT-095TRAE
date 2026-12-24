# -*- coding: utf-8 -*-
"""增量同步脚本：把 每日追加文件 中上次成功运行之后新增、且未入台账的文件，
生成 内容页 / 来源页，追加 专题页 与 MOC，回写台账。

输出全部写入 D 盘暂存区（镜像 E 盘结构），由用户镜像复制到 E 盘仓库。
链接按 E 盘最终位置计算，复制后即正确。
"""
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime
from pathlib import Path

SCRIPTS_DIR = Path(r"D:\桌面文件\2026赢科\scripts")
sys.path.insert(0, str(SCRIPTS_DIR))
import build_obsidian_wiki as bw  # noqa: E402

VAULT = Path(bw.VAULT_ROOT)
STAGING = Path(r"D:\桌面文件\2026赢科\增量同步暂存")
STAGING_META = STAGING / ".meta"
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"


# ------------------------------------------------------------------
# 1. 重定向 write_text：E 盘仓库路径 -> D 盘暂存（镜像结构）
# ------------------------------------------------------------------
def patched_write_text(path, content):
    p = Path(path)
    s = str(p)
    vs = str(VAULT)
    if s.lower().startswith(vs.lower()):
        rel = s[len(vs):].lstrip("\\/")
        dest = STAGING / rel
    else:
        dest = p
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(content.strip() + "\n", encoding="utf-8")


bw.write_text = patched_write_text


# ------------------------------------------------------------------
# 2. 读取既有台账
# ------------------------------------------------------------------
ledger = bw.read_json_file(bw.META_PATH) if bw.META_PATH.exists() else {}
tracked_paths = set()
for item in ledger.get("files", []):
    if isinstance(item, dict) and item.get("path"):
        tracked_paths.add(str(Path(item["path"])))

lsr_raw = str(ledger.get("last_successful_run_at") or "").strip()
last_successful_run_at = None
if lsr_raw:
    try:
        last_successful_run_at = datetime.strptime(lsr_raw, TIME_FORMAT)
    except ValueError:
        last_successful_run_at = None


def parse_time(value):
    if not value:
        return None
    try:
        return datetime.strptime(str(value).strip(), TIME_FORMAT)
    except ValueError:
        return None


# ------------------------------------------------------------------
# 3. 发现企业项目目录下的 每日追加文件 新文件
# ------------------------------------------------------------------
enterprise_dirs = [
    p for p in bw.discover_project_roots() if p.name[:2].startswith("20")
]

new_infos = []
diagnostics = []
for project_root in enterprise_dirs:
    project_name = bw.project_root_name(project_root)
    daily_dir = project_root / "每日追加文件"
    if not daily_dir.exists():
        continue
    for path in sorted(daily_dir.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(project_root)
        if bw.should_skip_file(rel):
            continue
        full_path = str(Path(path))
        if full_path in tracked_paths:
            continue
        try:
            stat = path.stat()
        except OSError:
            continue
        creation_time = datetime.fromtimestamp(stat.st_ctime)
        last_write_time = datetime.fromtimestamp(stat.st_mtime)
        candidate_time = max(creation_time, last_write_time)
        if last_successful_run_at is not None and candidate_time <= last_successful_run_at:
            continue

        layer = bw.guess_layer(rel)
        material_result = bw.resolve_material_context(project_name, rel)
        company = str(material_result["company"])
        unique_key = f"{project_name}/{rel.as_posix()}"
        topics = bw.assign_topics(rel, layer)
        high_value = bw.is_high_value(rel)
        evidence_name = None if high_value else bw.evidence_note_name(rel, layer)
        if evidence_name:
            evidence_name = bw.resolved_evidence_note_name(
                evidence_name,
                {
                    "material_scope": material_result["material_scope"],
                    "project_root": project_name,
                    "company": company,
                },
            )
        src_path = None
        if high_value:
            src_path = bw.source_note_path(rel, layer)
        content_path = bw.content_note_path(rel, layer, unique_key)
        top_label = rel.parts[0] if rel.parts else "根目录文件"
        directory_note = (
            bw.DIRECTORY_INDEX_DIR
            / f"目录索引-{bw.slugify_name(project_name)}-{bw.slugify_name(top_label)}.md"
        )
        vault_file_path = path if str(path).startswith(str(VAULT)) else None

        info = {
            "path": path,
            "project_root_path": project_root,
            "project_root": project_name,
            "rel": rel,
            "layer": layer,
            "source_zone": material_result["source_zone"],
            "material_scope": material_result["material_scope"],
            "scope_match_type": material_result["scope_match_type"],
            "company": company,
            "company_status": material_result["company_status"],
            "company_match_type": material_result["company_match_type"],
            "candidate_companies": material_result["candidate_companies"],
            "topics": topics,
            "high_value": high_value,
            "evidence_name": evidence_name,
            "source_note_path": src_path,
            "content_note_path": content_path,
            "content_note_name": content_path.stem,
            "directory_note": directory_note,
            "vault_file_path": vault_file_path,
            "name": path.name,
            "extension": path.suffix.lower(),
            "size": stat.st_size,
            "creation_time": creation_time,
            "last_write_time": last_write_time,
        }
        new_infos.append(info)
        diagnostics.append(
            {
                "name": path.name,
                "layer": layer,
                "classification": bw.LAYER_ORDER[layer],
                "material_scope": material_result["material_scope"],
                "scope_match_type": material_result["scope_match_type"],
                "company": company,
                "topics": topics,
                "high_value": high_value,
                "content_note": content_path.stem,
            }
        )

if not new_infos:
    print("本次无新增目标文件，无需更新知识库")
    sys.exit(0)

print(f"=== 发现新增文件 {len(new_infos)} 个 ===")
for d in diagnostics:
    print(
        f"  [{d['classification']}] scope={d['material_scope']}/{d['scope_match_type']} "
        f"hv={d['high_value']} company='{d['company']}' topics={d['topics']}"
    )
    print(f"      {d['name']}")
    print(f"      -> {d['content_note']}")

# ------------------------------------------------------------------
# 4. 生成内容页 + 来源页（复用构建脚本函数，输出经 patch 写入 D 盘暂存）
# ------------------------------------------------------------------
content_by_topic = bw.create_content_notes(new_infos)
source_by_topic = bw.create_source_notes(new_infos)

# ------------------------------------------------------------------
# 5. 追加受影响的专题页
# ------------------------------------------------------------------
affected_topics = set()
for info in new_infos:
    for t in info["topics"]:
        affected_topics.add(t)


def parse_bullet_wikilinks(text, section_header):
    """从某 ## 小节中提取 - [[name]] 列表"""
    idx = text.find(section_header)
    if idx < 0:
        return []
    start = idx + len(section_header)
    nxt = text.find("\n## ", start)
    segment = text[start:] if nxt < 0 else text[start:nxt]
    return re.findall(r"^-\s+\[\[([^\]]+)\]\]", segment, flags=re.MULTILINE)


def replace_section_list(text, section_header, items):
    """用新的 items 列表替换某 ## 小节的 - [[...]] 列表块"""
    idx = text.find(section_header)
    if idx < 0:
        return text
    start = idx + len(section_header)
    nxt = text.find("\n## ", start)
    head = text[:start]
    tail = text[nxt:] if nxt >= 0 else ""
    if items:
        block = "\n" + "\n".join(f"- [[{n}]]" for n in items) + "\n"
    else:
        block = "\n- 暂无内容页\n"
    return head + block + tail


updated_topics = []
for topic_name in sorted(affected_topics):
    tpath = bw.topic_path(topic_name)
    if not tpath.exists():
        continue
    text = tpath.read_text(encoding="utf-8")
    # 内容页
    existing_content = set(parse_bullet_wikilinks(text, "## 三、关联内容页"))
    for info in content_by_topic.get(topic_name, []):
        existing_content.add(info["content_note_name"])
    # 来源页
    existing_source = set(parse_bullet_wikilinks(text, "## 二、关联来源笔记"))
    for info in source_by_topic.get(topic_name, []):
        if info.get("source_note_name"):
            existing_source.add(info["source_note_name"])
    new_text = replace_section_list(
        text, "## 二、关联来源笔记", sorted(existing_source)
    )
    new_text = replace_section_list(
        new_text, "## 三、关联内容页", sorted(existing_content)
    )
    # 覆盖情况计数
    new_text = re.sub(
        r"(当前关联原始文件数：`)(\d+)(`)",
        lambda m: f"{m.group(1)}{int(m.group(2)) + len([i for i in new_infos if topic_name in i['topics']])}{m.group(3)}",
        new_text,
        count=1,
    )
    bw.write_text(tpath, new_text)
    updated_topics.append(topic_name)

# ------------------------------------------------------------------
# 6. 更新受影响层级的 MOC 计数
# ------------------------------------------------------------------
affected_layers = sorted({info["layer"] for info in new_infos})
updated_mocs = []
for layer in affected_layers:
    moc_path = bw.MOC_PATHS[layer]
    if not moc_path.exists():
        continue
    text = moc_path.read_text(encoding="utf-8")
    layer_files = [i for i in new_infos if i["layer"] == layer]
    file_delta = len(layer_files)
    source_delta = sum(1 for i in layer_files if i["high_value"])
    evidence_delta = len({i["evidence_name"] for i in layer_files if i["evidence_name"]})

    def bump(m):
        return f"{m.group(1)}{int(m.group(2)) + delta}{m.group(3)}"

    deltas = {
        "覆盖原始文件数": file_delta,
        "高价值来源笔记数": source_delta,
        "内容页数": file_delta,
        "批次证据笔记数": evidence_delta,
    }
    new_text = text
    for label, delta in deltas.items():
        new_text = re.sub(
            rf"(- {label}：`)(\d+)(`)",
            lambda m, d=delta: f"{m.group(1)}{int(m.group(2)) + d}{m.group(3)}",
            new_text,
            count=1,
        )
    bw.write_text(moc_path, new_text)
    updated_mocs.append(moc_path.stem)

# ------------------------------------------------------------------
# 7. 回写台账（追加新记录 + 刷新 last_successful_run_at）
# ------------------------------------------------------------------
now_str = datetime.now().strftime(TIME_FORMAT)
new_records = []
for info in new_infos:
    new_records.append(
        {
            "path": str(Path(info["path"]).as_posix()).replace("/", "\\"),
            "vault_path": (
                str(Path(info["vault_file_path"]).as_posix()).replace("/", "\\")
                if info.get("vault_file_path")
                else ""
            ),
            "name": info["name"],
            "extension": info["extension"],
            "size": info["size"],
            "creation_time": info["creation_time"].strftime(TIME_FORMAT),
            "last_write_time": info["last_write_time"].strftime(TIME_FORMAT),
            "processed_at": now_str,
            "classification": bw.LAYER_ORDER[info["layer"]],
            "project_root": info["project_root"],
            "source_zone": info["source_zone"],
            "material_scope": info["material_scope"],
            "scope_match_type": info["scope_match_type"],
            "company": info["company"],
            "company_status": info["company_status"],
            "company_match_type": info["company_match_type"],
            "candidate_companies": info["candidate_companies"],
            "extract_status": info.get("extract_status"),
            "content_note": info["content_note_name"],
            "note_targets": info["note_targets"],
        }
    )

payload = dict(ledger)
payload["updated_at"] = now_str
payload["last_successful_run_at"] = now_str
payload["files"] = list(ledger.get("files", [])) + new_records

STAGING_META.mkdir(parents=True, exist_ok=True)
ledger_dest = STAGING_META / "processed-files.json"
ledger_dest.write_text(
    json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
)

# ------------------------------------------------------------------
# 8. 汇总
# ------------------------------------------------------------------
shared_count = sum(1 for i in new_infos if i["material_scope"] == "shared")
company_count = sum(1 for i in new_infos if i["material_scope"] == "company")
unresolved_count = sum(
    1 for i in new_infos if i["material_scope"] == "unresolved"
)
hv_count = sum(1 for i in new_infos if i["high_value"])

print("\n=== 本次处理摘要 ===")
print(f"新增文件数：{len(new_infos)}")
print(f"共享材料数：{shared_count}")
print(f"企业材料数：{company_count}")
print(f"待识别材料数：{unresolved_count}")
print(f"高价值来源笔记数：{hv_count}")
print(f"更新专题数：{len(updated_topics)} -> {updated_topics}")
print(f"更新 MOC 数：{len(updated_mocs)} -> {updated_mocs}")
print(f"台账刷新：last_successful_run_at = {now_str}")
print(f"\n暂存根目录：{STAGING}")
print("用户需将 暂存区 内容镜像复制到 E 盘仓库同名路径。")
