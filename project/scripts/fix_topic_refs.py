# -*- coding: utf-8 -*-
"""Fix topic references in newly created content and source pages."""
from pathlib import Path

VAULT = Path(r"E:\Obsidian\高新、研发费用加计扣除仓")
CONTENT_DIR = VAULT / "91 内容页" / "法规政策与案例"
SOURCE_DIR = VAULT / "90 来源材料索引" / "法规政策与案例"

# Files to fix
FILES_TO_FIX = [
    "内容-2026.08.05_2026年高新技术企业研发费用归集操作手册-0cbe4ca2.md",
    "内容-2026.08.05委外研发合规管理与风险防范-8bf99b9a.md",
    "内容-2026.08.06研发活动认定标准与加计扣除合规指引【重要】-1bff2cae.md",
    "内容-2026.08.06赢科研发项目不相符内容与认定标准对照清单【重要】-336ce73a.md",
    "内容-2026.08.07赢科研发项目技术创新成果报告_V3审查与修改前后风险评估-8f2cace2.md",
    "内容-2026.08.07赢科研发项目技术创新成果报告_税务稽查审查意见-c2bf6c91.md",
    "内容-2026.08.10V4版补充文档与08.08审查意见逐项对比分析-b09af466.md",
    "内容-2026.08.10四个必保研发项目_补充文档修订版综合审查比对总表-fa30c4b8.md",
    "内容-2026.08.10研发活动认定标准与加计扣除合规指引-4d0d4fff.md",
    "内容-2026.08.10赢科研发项目不相符内容与认定标准对照清单-12121bbf.md",
    "内容-2026.08.10赢科研发项目技术创新成果报告_V3审查与修改前后风险评估-28f3d830.md",
    "内容-2026.08.10赢科研发项目技术创新成果报告_V3补充审查与详细说明框架填充-ce63d214.md",
    "内容-2026.08.10赢科研发项目技术创新成果报告_税务稽查审查意见-26750a7a.md",
    "内容-2026.08.10项目一_汽车服务生态_修订版与税务稽查审查-54e8fb4e.md",
    "内容-2026.08.10项目三_整车及经销商保险科技赋能_修订版与税务稽查审查-e9ba7b47.md",
    "内容-2026.08.10项目二_车险生态数字赋能_修订版与税务稽查审查-eb612859.md",
    "内容-2026.08.10项目四_赢科全链路数据中台_修订版与税务稽查审查-27cb69e5.md",
    "内容-2026.08.11四个项目创新性独特性与研发活动符合性深度审查报告-4b9d968f.md",
    "内容-2026.08.12对公账户三类违规情形与合规申报指引-ef83feb9.md",
    "内容-2026.08.12研发活动边界判定与费用归集指引-fe99de58.md",
    "内容-四个项目V4创新性与独特性税务稽查标准评估-3ab256a2.md",
]

# Topic mapping by file keyword
TOPIC_MAP = [
    ("归集操作手册", "专题-研发费用加计扣除法规"),
    ("委外研发", "专题-研发费用加计扣除法规"),
    ("研发活动认定标准", "专题-研发费用加计扣除法规"),
    ("研发活动边界判定", "专题-研发费用加计扣除法规"),
    ("不相符内容与认定标准对照清单", "专题-高新技术企业认定法规"),
    ("技术创新成果报告", "专题-典型案例与核查要点"),
    ("V4版补充文档", "专题-典型案例与核查要点"),
    ("四个必保研发项目", "专题-典型案例与核查要点"),
    ("项目一_汽车服务生态", "专题-典型案例与核查要点"),
    ("项目三_整车及经销商", "专题-典型案例与核查要点"),
    ("项目二_车险生态", "专题-典型案例与核查要点"),
    ("项目四_赢科全链路", "专题-典型案例与核查要点"),
    ("四个项目创新性", "专题-典型案例与核查要点"),
    ("对公账户", "专题-典型案例与核查要点"),
    ("四个项目V4", "专题-典型案例与核查要点"),
]

def get_topic(filename):
    for keyword, topic in TOPIC_MAP:
        if keyword in filename:
            return topic
    return "专题-研发费用加计扣除法规"

for fname in FILES_TO_FIX:
    for dir_path in [CONTENT_DIR, SOURCE_DIR]:
        fpath = dir_path / fname.replace("内容-", "来源-") if dir_path == SOURCE_DIR else dir_path / fname
        if not fpath.exists():
            # Try alternate
            if dir_path == SOURCE_DIR:
                alt = fname.replace("内容-", "").rsplit("-", 1)[0]
                fpath = dir_path / f"来源-{alt}.md"
            if not fpath.exists():
                continue

        content = fpath.read_text(encoding="utf-8")
        topic = get_topic(fname)

        # Replace non-existent topic references
        content = content.replace("[[专题-研发费用加计扣除政策]]", f"[[{topic}]]")
        content = content.replace("[[专题-研发活动认定与合规]]", f"[[{topic}]]")

        fpath.write_text(content, encoding="utf-8")
        print(f"Fixed: {fpath.name} -> {topic}")

print("Done!")