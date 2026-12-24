# -*- coding: utf-8 -*-
"""Update MOC and topic pages with new source/content entries."""
from pathlib import Path

VAULT = Path(r"E:\Obsidian\高新、研发费用加计扣除仓")

# New source entries grouped by topic
NEW_BY_TOPIC = {
    "专题-研发费用加计扣除法规": [
        ("来源-2026.08.05_2026年高新技术企业研发费用归集操作手册", "内容-2026.08.05_2026年高新技术企业研发费用归集操作手册-0cbe4ca2"),
        ("来源-2026.08.05委外研发合规管理与风险防范", "内容-2026.08.05委外研发合规管理与风险防范-8bf99b9a"),
        ("来源-2026.08.06研发活动认定标准与加计扣除合规指引【重要】", "内容-2026.08.06研发活动认定标准与加计扣除合规指引【重要】-1bff2cae"),
        ("来源-2026.08.10研发活动认定标准与加计扣除合规指引", "内容-2026.08.10研发活动认定标准与加计扣除合规指引-4d0d4fff"),
        ("来源-2026.08.12研发活动边界判定与费用归集指引", "内容-2026.08.12研发活动边界判定与费用归集指引-fe99de58"),
    ],
    "专题-高新技术企业认定法规": [
        ("来源-2026.08.06赢科研发项目不相符内容与认定标准对照清单【重要】", "内容-2026.08.06赢科研发项目不相符内容与认定标准对照清单【重要】-336ce73a"),
        ("来源-2026.08.10赢科研发项目不相符内容与认定标准对照清单", "内容-2026.08.10赢科研发项目不相符内容与认定标准对照清单-12121bbf"),
    ],
    "专题-典型案例与核查要点": [
        ("来源-2026.08.07赢科研发项目技术创新成果报告_V3审查与修改前后风险评估", "内容-2026.08.07赢科研发项目技术创新成果报告_V3审查与修改前后风险评估-8f2cace2"),
        ("来源-2026.08.07赢科研发项目技术创新成果报告_税务稽查审查意见", "内容-2026.08.07赢科研发项目技术创新成果报告_税务稽查审查意见-c2bf6c91"),
        ("来源-2026.08.10V4版补充文档与08.08审查意见逐项对比分析", "内容-2026.08.10V4版补充文档与08.08审查意见逐项对比分析-b09af466"),
        ("来源-2026.08.10四个必保研发项目_补充文档修订版综合审查比对总表", "内容-2026.08.10四个必保研发项目_补充文档修订版综合审查比对总表-fa30c4b8"),
        ("来源-2026.08.10赢科研发项目技术创新成果报告_V3审查与修改前后风险评估", "内容-2026.08.10赢科研发项目技术创新成果报告_V3审查与修改前后风险评估-28f3d830"),
        ("来源-2026.08.10赢科研发项目技术创新成果报告_V3补充审查与详细说明框架填充", "内容-2026.08.10赢科研发项目技术创新成果报告_V3补充审查与详细说明框架填充-ce63d214"),
        ("来源-2026.08.10赢科研发项目技术创新成果报告_税务稽查审查意见", "内容-2026.08.10赢科研发项目技术创新成果报告_税务稽查审查意见-26750a7a"),
        ("来源-2026.08.10项目一_汽车服务生态_修订版与税务稽查审查", "内容-2026.08.10项目一_汽车服务生态_修订版与税务稽查审查-54e8fb4e"),
        ("来源-2026.08.10项目三_整车及经销商保险科技赋能_修订版与税务稽查审查", "内容-2026.08.10项目三_整车及经销商保险科技赋能_修订版与税务稽查审查-e9ba7b47"),
        ("来源-2026.08.10项目二_车险生态数字赋能_修订版与税务稽查审查", "内容-2026.08.10项目二_车险生态数字赋能_修订版与税务稽查审查-eb612859"),
        ("来源-2026.08.10项目四_赢科全链路数据中台_修订版与税务稽查审查", "内容-2026.08.10项目四_赢科全链路数据中台_修订版与税务稽查审查-27cb69e5"),
        ("来源-2026.08.11四个项目创新性独特性与研发活动符合性深度审查报告", "内容-2026.08.11四个项目创新性独特性与研发活动符合性深度审查报告-4b9d968f"),
        ("来源-2026.08.12对公账户三类违规情形与合规申报指引", "内容-2026.08.12对公账户三类违规情形与合规申报指引-ef83feb9"),
        ("来源-四个项目V4创新性与独特性税务稽查标准评估", "内容-四个项目V4创新性与独特性税务稽查标准评估-3ab256a2"),
    ],
}

# Update MOC-法规政策与案例
moc_path = VAULT / "01 法规政策与案例" / "MOC-法规政策与案例.md"
moc_content = moc_path.read_text(encoding="utf-8")
# Update counts: 78 original + 21 new = 99
moc_content = moc_content.replace("覆盖原始文件数：`78`", "覆盖原始文件数：`99`")
moc_content = moc_content.replace("高价值来源笔记数：`71`", "高价值来源笔记数：`92`")
moc_content = moc_content.replace("内容页数：`78`", "内容页数：`99`")
moc_path.write_text(moc_content, encoding="utf-8")
print(f"Updated MOC-法规政策与案例 (counts: 78->99, 71->92)")

# Update each topic page
for topic_name, entries in NEW_BY_TOPIC.items():
    topic_path = VAULT / "01 法规政策与案例" / f"{topic_name}.md"
    if not topic_path.exists():
        print(f"SKIP: {topic_name}.md not found")
        continue

    content = topic_path.read_text(encoding="utf-8")

    # Add source entries
    source_marker = "## 二、关联来源笔记"
    new_source_lines = "\n".join(f"- [[{s}]]" for s, _ in entries)
    if source_marker in content:
        # Insert after the last existing source entry
        lines = content.split("\n")
        source_section_idx = None
        for i, line in enumerate(lines):
            if line.strip() == source_marker:
                source_section_idx = i
                break

        if source_section_idx is not None:
            # Find the end of source section (next ## section)
            end_idx = None
            for j in range(source_section_idx + 1, len(lines)):
                if lines[j].startswith("## "):
                    end_idx = j
                    break
            if end_idx is None:
                end_idx = len(lines)

            # Insert new entries before the next section
            for source_name, _ in entries:
                entry_line = f"- [[{source_name}]]"
                if entry_line not in content:
                    lines.insert(end_idx, entry_line)
                    end_idx += 1

            content = "\n".join(lines)

    # Add content entries
    content_marker = "## 三、关联内容页"
    if content_marker in content:
        lines = content.split("\n")
        content_section_idx = None
        for i, line in enumerate(lines):
            if line.strip() == content_marker:
                content_section_idx = i
                break

        if content_section_idx is not None:
            end_idx = None
            for j in range(content_section_idx + 1, len(lines)):
                if lines[j].startswith("## "):
                    end_idx = j
                    break
            if end_idx is None:
                end_idx = len(lines)

            for _, content_name in entries:
                entry_line = f"- [[{content_name}]]"
                if entry_line not in content:
                    lines.insert(end_idx, entry_line)
                    end_idx += 1

            content = "\n".join(lines)

    # Update coverage count
    import re
    count_match = re.search(r'当前关联原始文件数：`(\d+)`', content)
    if count_match:
        old_count = int(count_match.group(1))
        new_count = old_count + len(entries)
        content = content.replace(
            f"当前关联原始文件数：`{old_count}`",
            f"当前关联原始文件数：`{new_count}`"
        )

    topic_path.write_text(content, encoding="utf-8")
    print(f"Updated {topic_name} (+{len(entries)} entries)")

print("Done!")