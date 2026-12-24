# -*- coding: utf-8 -*-
"""Incremental sync script for daily append files."""
import hashlib
import json
import os
from datetime import datetime
from pathlib import Path

VAULT = Path(r"E:\Obsidian\高新、研发费用加计扣除仓")
META = VAULT / ".meta" / "processed-files.json"
NOW = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
TODAY = datetime.now().strftime("%Y-%m-%d")

NEW_FILES = [
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.05_2026年高新技术企业研发费用归集操作手册.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.05委外研发合规管理与风险防范.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.06研发活动认定标准与加计扣除合规指引【重要】.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.06赢科研发项目不相符内容与认定标准对照清单【重要】.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.07赢科研发项目技术创新成果报告_V3审查与修改前后风险评估.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.07赢科研发项目技术创新成果报告_税务稽查审查意见.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10V4版补充文档与08.08审查意见逐项对比分析.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10四个必保研发项目_补充文档修订版综合审查比对总表.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10研发活动认定标准与加计扣除合规指引.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10赢科研发项目不相符内容与认定标准对照清单.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10赢科研发项目技术创新成果报告_V3审查与修改前后风险评估.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10赢科研发项目技术创新成果报告_V3补充审查与详细说明框架填充.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10赢科研发项目技术创新成果报告_税务稽查审查意见.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10项目一_汽车服务生态_修订版与税务稽查审查.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10项目三_整车及经销商保险科技赋能_修订版与税务稽查审查.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10项目二_车险生态数字赋能_修订版与税务稽查审查.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10项目四_赢科全链路数据中台_修订版与税务稽查审查.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.11四个项目创新性独特性与研发活动符合性深度审查报告.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.12对公账户三类违规情形与合规申报指引.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.12研发活动边界判定与费用归集指引.md",
    r"E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\四个项目V4创新性与独特性税务稽查标准评估.md",
]

CONTENT_DIR = VAULT / "91 内容页" / "法规政策与案例"
SOURCE_DIR = VAULT / "90 来源材料索引" / "法规政策与案例"

CONTENT_DIR.mkdir(parents=True, exist_ok=True)
SOURCE_DIR.mkdir(parents=True, exist_ok=True)


def short_hash(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:8]


def short_name(filename: str) -> str:
    name = Path(filename).stem
    for ch in "[]|#^":
        name = name.replace(ch, "")
    return name


def make_content_page(file_path: str, name: str, ext: str, short_n: str, hash_val: str) -> str:
    content_note_name = f"内容-{short_n}-{hash_val}"
    source_note_name = f"来源-{short_n}"

    try:
        raw = Path(file_path).read_text(encoding="utf-8")
    except Exception:
        raw = f"[无法读取文件内容: {file_path}]"

    if len(raw) > 4000:
        summary = raw[:3000] + "\n\n...（内容过长，已截断，请查看原文件）"
    else:
        summary = raw

    return f"""---
title: {content_note_name}
date: {TODAY}
tags:
  - content
  - 法规政策与案例
  - shared
source: {file_path}
category: 财税知识
status: 已整理
type: content
layer: 法规政策与案例
project_root: 2026赢科
source_zone: daily_append
material_scope: shared
scope_match_type: subdirectory
company_status: not_applicable
aliases:
  - {short_n}
---

# {content_note_name}

> [!abstract]
> 本页用于承载源文件 `{name}` 的 Markdown 内容，便于在 Obsidian / LLM 查询过程中直接查看正文。

## 一、文件入口

- 原始文件路径：`{file_path}`
- 所属项目目录：`2026赢科`
- 来源分区：`daily_append`（每日追加文件 → 共享知识层）
- 文件类型：`{ext}`
- 打开原文件：[打开仓内原文件](<../../2026赢科/每日追加文件/共享知识层/{name}>)
- 上级：[[MOC-法规政策与案例]]
- 上级：共享知识层（无企业 MOC）

## 二、关联导航

- 来源：[[{source_note_name}]]
- 本文件未进入批次证据页。
- 上级：[[MOC-总索引]]
- 所属专题：
  - [[专题-研发费用加计扣除政策]]
  - [[专题-研发活动认定与合规]]

## 三、内容摘要

> 本文件来自 `每日追加文件\\共享知识层`，由自动化增量同步生成。以下为正文内容摘录。

## 四、正文内容

{summary}

## 五、归档信息

- 整理时间：{TODAY}
- 来源链接：[{name}](<../../2026赢科/每日追加文件/共享知识层/{name}>)
- 文档状态：已整理
- 处理批次：增量同步 {NOW}
"""


def make_source_page(file_path: str, name: str, ext: str, size: int,
                     creation_time: str, last_write_time: str,
                     short_n: str, hash_val: str) -> str:
    content_note_name = f"内容-{short_n}-{hash_val}"
    source_note_name = f"来源-{short_n}"

    return f"""---
title: {source_note_name}
date: {TODAY}
tags:
  - source
  - 法规政策与案例
  - shared
source: {file_path}
category: 财税知识
status: 已整理
type: source
layer: 法规政策与案例
project_root: 2026赢科
source_zone: daily_append
material_scope: shared
scope_match_type: subdirectory
company_status: not_applicable
aliases:
  - {short_n}
---

# {source_note_name}

> [!abstract]
> 本页是源文件 `{name}` 的来源说明页，用于承接分类、价值判断和跳转入口。

## 一、来源信息

- 原始文件：`{file_path}`
- 所属项目目录：`2026赢科`
- 来源分区：`daily_append`（每日追加文件 → 共享知识层）
- 文件类型：`{ext}`
- 文件大小：`{size}` 字节
- 创建时间：`{creation_time}`
- 最后修改：`{last_write_time}`

## 二、归类结果

- 上级：[[MOC-法规政策与案例]]
- 上级：共享知识层（无企业 MOC）
- 所属专题：
  - [[专题-研发费用加计扣除政策]]
  - [[专题-研发活动认定与合规]]

## 三、内容入口

- 内容：[[{content_note_name}]]

## 四、文本摘录

> 本文件来自 `每日追加文件\\共享知识层`，由自动化增量同步生成。

## 五、关联导航

- 上级：[[MOC-总索引]]
- 上级：[[MOC-法规政策与案例]]
"""


def main():
    ledger = json.loads(META.read_text(encoding="utf-8"))
    new_entries = []
    processed = 0

    for file_path in NEW_FILES:
        p = Path(file_path)
        if not p.exists():
            print(f"SKIP (not found): {file_path}")
            continue

        stat = p.stat()
        name = p.name
        ext = p.suffix.lower()
        size = stat.st_size
        creation_time = datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S")
        last_write_time = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")
        short_n = short_name(name)
        hash_val = short_hash(name)

        print(f"Processing: {name}")

        # Content page
        content_text = make_content_page(file_path, name, ext, short_n, hash_val)
        content_note_name = f"内容-{short_n}-{hash_val}"
        content_path = CONTENT_DIR / f"{content_note_name}.md"
        content_path.write_text(content_text, encoding="utf-8")
        print(f"  -> Content: {content_note_name}.md")

        # Source page
        source_text = make_source_page(file_path, name, ext, size, creation_time, last_write_time, short_n, hash_val)
        source_note_name = f"来源-{short_n}"
        source_path = SOURCE_DIR / f"{source_note_name}.md"
        source_path.write_text(source_text, encoding="utf-8")
        print(f"  -> Source: {source_note_name}.md")

        entry = {
            "path": file_path,
            "vault_path": file_path,
            "project_root": "2026赢科",
            "name": name,
            "extension": ext,
            "size": size,
            "creation_time": creation_time,
            "last_write_time": last_write_time,
            "processed_at": NOW,
            "classification": "shared",
            "material_scope": "shared",
            "scope_match_type": "subdirectory",
            "company": "",
            "candidate_companies": [],
            "content_note": f"{content_note_name}.md",
            "note_targets": [f"{content_note_name}.md", f"{source_note_name}.md"],
            "source_zone": "daily_append",
        }
        new_entries.append(entry)
        processed += 1

    print(f"\n=== Total processed: {processed} files ===")

    # Update ledger
    ledger["files"].extend(new_entries)
    ledger["last_successful_run_at"] = NOW
    ledger["updated_at"] = NOW

    META.write_text(json.dumps(ledger, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Ledger updated: last_successful_run_at = {NOW}")
    print(f"Total files in ledger: {len(ledger['files'])}")
    print("Done!")


if __name__ == "__main__":
    main()