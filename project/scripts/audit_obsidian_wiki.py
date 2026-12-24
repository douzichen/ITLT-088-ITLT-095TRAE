from __future__ import annotations

import json
import os
import re
from collections import Counter, defaultdict
from pathlib import Path


VAULT_ROOT = Path(
    os.environ.get("WIKI_VAULT_ROOT", r"E:\Obsidian\高新、研发费用加计扣除仓")
)
PROJECT_ROOT = Path(os.environ.get("WIKI_PROJECT_ROOT", str(VAULT_ROOT)))
META_PATH = VAULT_ROOT / ".meta" / "processed-files.json"
COMPANY_REGISTRY_PATH = VAULT_ROOT / ".meta" / "company-registry.json"
COMPANY_ROOT = VAULT_ROOT / "05 企业专区"

UNRESOLVED_COMPANY_NAME = "待识别企业"
UNRESOLVED_COMPANY_FOLDER = "00 待识别企业"

SKIP_EXTS = {".xlsx", ".xls", ".jpg", ".jpeg", ".png"}
SKIP_NAME_KEYWORDS = ["劳动合同", "借调协议", "借调合同"]
INTERNAL_SKIP_TOPS = {".trae", "docs", "scripts", "_rebuilt_vault", "__pycache__"}
ROOT_SKIP_FILES = {"README.md", "scan_new_files.py", "项目任务规则.md"}
SKIP_FILE_EXTS = {".pyc"}

# 链接审查范围控制（2026-11-11 坏链修复）：
# - LINK_SCAN_SKIP_TOPS：备份区（.codebuddy），非知识库正式内容，不参与链接扫描与笔记名解析
# - 项目源文件区顶层目录（discover_project_roots 动态得到）：原始材料的内部引用不属审查范围
# - ROOT_WORKFLOW_FILES：根目录工作流文档（含示例占位链接），不参与链接扫描
LINK_SCAN_SKIP_TOPS = {".codebuddy"}
ROOT_WORKFLOW_FILES = {
    "README.md",
    "scan_new_files.py",
    "项目任务规则.md",
    "agent.md",
    "handoff.md",
    "SKILL.md",
    "MOC_handoff.md",
}

VAULT_SKIP_TOPS = {
    ".meta",
    ".obsidian",
    "00 总索引",
    "01 法规政策与案例",
    "02 企业研发费用加计扣除问题",
    "03 高新复审",
    "04 合规指导",
    "05 企业专区",
    "90 来源材料索引",
    "91 内容页",
    # 税种分区（生成笔记区，非源材料区；新增税种目录时必须同步此清单，见 agent.md）
    "增值税",
    "企业所得税",
    "房产税、土地使用税",
    "个人所得税",
    "印花税",
    # 主题分区（生成笔记区，非源材料区；2026-11-20 新增，见 项目任务规则.md 步骤1.5）
    "股票、政治、经济",
}

SOURCE_ZONE_STARTUP = "startup"
SOURCE_ZONE_DAILY = "daily_append"
VALID_SOURCE_ZONES = {SOURCE_ZONE_STARTUP, SOURCE_ZONE_DAILY}
VALID_CLASSIFICATIONS = {
    "法规政策与案例",
    "企业研发费用加计扣除问题",
    "高新复审",
    "合规指导",
    "股票、政治、经济",
}
VALID_MATERIAL_SCOPES = {"shared", "company", "unresolved"}
VALID_SCOPE_MATCH_TYPES = {
    "subdirectory",
    "filename_keyword",
    "company_registry",
    "project_root",
    "fallback_unresolved",
    "user_confirmed",
}
VALID_COMPANY_STATUSES = {"matched", "alias_matched", "unresolved", "not_applicable"}

REQUIRED_BASE_FILES = [
    VAULT_ROOT / "00 总索引" / "MOC-总索引.md",
    VAULT_ROOT / "MOC总索引.md",
    VAULT_ROOT / "01 法规政策与案例" / "MOC-法规政策与案例.md",
    VAULT_ROOT / "02 企业研发费用加计扣除问题" / "MOC-企业研发费用加计扣除问题.md",
    VAULT_ROOT / "03 高新复审" / "MOC-高新复审.md",
    VAULT_ROOT / "04 合规指导" / "MOC-合规指导.md",
    VAULT_ROOT / "05 企业专区" / "MOC-企业索引.md",
]

REQUIRED_TOPICS = [
    "专题-研发费用加计扣除法规",
    "专题-高新技术企业认定法规",
    "专题-典型案例与核查要点",
    "专题-企业研发费用加计扣除常见问题",
    "专题-借调与外聘研发人员",
    "专题-委外研发与合同备案",
    "专题-创新性说明与项目答复",
    "专题-高新复审总体资料地图",
    "专题-专项报告与财务说明",
    "专题-抽凭与发票附件",
    "专题-企业合规整改框架",
    "专题-研发证据链与资料清单",
    "专题-制度与操作规范",
]

COMPANY_PAGE_TITLES = {
    "profile": "企业-{company}-业务背景与主体信息",
    "data": "企业-{company}-资料与数据地图",
    "risk": "企业-{company}-税务问题与风险",
    "plan": "企业-{company}-合规方案与顾问输出",
}


def normalize_path(value: str | Path) -> str:
    return str(Path(value)).replace("/", "\\")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def extract_wikilinks(text: str) -> list[str]:
    matches = re.findall(r"\[\[([^\]]+)\]\]", text)
    links = []
    for match in matches:
        target = match.split("|", 1)[0].split("#", 1)[0].strip()
        if target:
            links.append(target)
    return links


def link_target_exists(
    target: str,
    md_by_stem: dict[str, list[Path]],
    attachment_names: set[str],
    vault_root: Path,
) -> bool:
    """链接目标是否存在：笔记/图谱名、路径式 wikilink、带扩展名的附件引用"""
    if target in md_by_stem:
        return True
    if "/" in target or "\\" in target:
        norm = target.replace("\\", "/")
        return (vault_root / norm).exists() or (vault_root / (norm + ".md")).exists()
    return target in attachment_names


def extract_frontmatter_field(text: str, field: str) -> str | None:
    match = re.search(rf"(?m)^{re.escape(field)}:\s*(.+)$", text)
    if not match:
        return None
    return match.group(1).strip()


def parse_count(text: str, label: str) -> int | None:
    match = re.search(rf"{re.escape(label)}：`(\d+)`", text)
    return int(match.group(1)) if match else None


def should_skip(rel_path: Path) -> bool:
    if rel_path.parts and rel_path.parts[0] in INTERNAL_SKIP_TOPS:
        return True
    if len(rel_path.parts) == 1 and rel_path.name in ROOT_SKIP_FILES:
        return True
    if rel_path.suffix.lower() in SKIP_EXTS:
        return True
    if rel_path.suffix.lower() in SKIP_FILE_EXTS:
        return True
    if any(keyword in rel_path.name for keyword in SKIP_NAME_KEYWORDS):
        return True
    return False


def discover_project_roots() -> list[Path]:
    if PROJECT_ROOT != VAULT_ROOT:
        return [PROJECT_ROOT]

    roots: list[Path] = []
    for path in sorted(VAULT_ROOT.iterdir()):
        if not path.is_dir():
            continue
        if path.name in VAULT_SKIP_TOPS:
            continue
        roots.append(path)
    return roots


def collect_source_files() -> list[Path]:
    files: list[Path] = []
    for project_root in discover_project_roots():
        for path in project_root.rglob("*"):
            if not path.is_file():
                continue
            rel = path.relative_to(project_root)
            if should_skip(rel):
                continue
            files.append(path)
    return sorted(files)


def load_company_registry() -> dict[str, dict[str, object]]:
    if not COMPANY_REGISTRY_PATH.exists():
        return {}

    payload = read_json(COMPANY_REGISTRY_PATH)
    registry: dict[str, dict[str, object]] = {}
    for item in payload.get("companies", []):
        if not isinstance(item, dict):
            continue
        company_name = str(item.get("company_name", "")).strip()
        if not company_name:
            continue
        registry[company_name] = {
            "company_name": company_name,
            "project_folder": str(item.get("project_folder") or "").strip(),
            "folder_name": str(item.get("folder_name") or company_name).strip()
            or company_name,
            "aliases": item.get("aliases", []),
            "keywords": item.get("keywords", []),
        }
    return registry


def discover_company_dirs() -> dict[str, Path]:
    if not COMPANY_ROOT.exists():
        return {}
    results: dict[str, Path] = {}
    for path in COMPANY_ROOT.iterdir():
        if not path.is_dir():
            continue
        if path.name == UNRESOLVED_COMPANY_FOLDER:
            continue
        results[path.name] = path
    return results


def company_moc_name(company: str) -> str:
    return f"MOC-{company}"


def required_company_files(company: str, folder: Path) -> list[Path]:
    return [
        folder / f"{company_moc_name(company)}.md",
        folder / f"{COMPANY_PAGE_TITLES['profile'].format(company=company)}.md",
        folder / f"{COMPANY_PAGE_TITLES['data'].format(company=company)}.md",
        folder / f"{COMPANY_PAGE_TITLES['risk'].format(company=company)}.md",
        folder / f"{COMPANY_PAGE_TITLES['plan'].format(company=company)}.md",
    ]


def valid_companies(tracked_files: list[dict]) -> set[str]:
    companies = set(discover_company_dirs())
    companies |= set(load_company_registry())
    companies |= {
        str(item.get("company")).strip()
        for item in tracked_files
        if isinstance(item, dict) and str(item.get("company") or "").strip()
    }
    companies.add(UNRESOLVED_COMPANY_NAME)
    return {company for company in companies if company}


def expected_company_moc(text: str) -> str | None:
    material_scope = extract_frontmatter_field(text, "material_scope")
    company = extract_frontmatter_field(text, "company")
    if material_scope == "company" and company:
        return company_moc_name(company)
    if material_scope == "unresolved":
        return company_moc_name(UNRESOLVED_COMPANY_NAME)
    return None


def main() -> None:
    findings: list[dict[str, str]] = []

    if not META_PATH.exists():
        findings.append(
            {"severity": "critical", "message": f"缺少增量台账：{META_PATH}"}
        )
        print(
            json.dumps(
                {"ok": False, "findings": findings}, ensure_ascii=False, indent=2
            )
        )
        return

    tracked = read_json(META_PATH)
    tracked_files: list[dict] = tracked.get("files", [])
    source_files = collect_source_files()
    project_roots = discover_project_roots()
    project_root_names = {path.name for path in project_roots}
    valid_company_set = valid_companies(tracked_files)

    md_files = sorted(VAULT_ROOT.rglob("*.md"))
    md_by_stem: dict[str, list[Path]] = defaultdict(list)
    md_texts: dict[Path, str] = {}
    for path in md_files:
        md_texts[path] = path.read_text(encoding="utf-8")
        if ".codebuddy" in path.parts:
            # 备份区笔记不参与笔记名解析（避免备份同名页造成歧义链接）
            continue
        md_by_stem[path.stem].append(path)

    # Canvas 知识图谱文件也参与 wikilink 解析（笔记可用 [[图谱名]] 引用 Canvas）
    for path in sorted(VAULT_ROOT.rglob("*.canvas")):
        if ".codebuddy" in path.parts:
            continue
        md_by_stem[path.stem].append(path)

    # 全仓真实文件名索引（排除备份区）：支持 [[附件.pdf]] 等带扩展名引用
    attachment_names: set[str] = set()
    for path in VAULT_ROOT.rglob("*"):
        if path.is_file() and ".codebuddy" not in path.parts:
            attachment_names.add(path.name)

    actual_counts = {
        "md_total": len(md_files),
        "source_notes": sum(1 for p in md_files if p.name.startswith("来源-")),
        "content_notes": sum(1 for p in md_files if p.name.startswith("内容-")),
        "evidence_notes": sum(1 for p in md_files if p.name.startswith("证据-")),
        "topic_notes": sum(1 for p in md_files if p.name.startswith("专题-")),
        "directory_indexes": sum(1 for p in md_files if p.name.startswith("目录索引-")),
        "company_dirs": len(discover_company_dirs()),
    }
    placeholder_content = [
        p.name
        for p in md_files
        if p.name.startswith("内容-")
        and (
            "当前未提取到可用正文。" in md_texts[p]
            or "当前文件类型无法稳定提取全文。" in md_texts[p]
        )
    ]

    for required in REQUIRED_BASE_FILES:
        if not required.exists():
            findings.append(
                {"severity": "critical", "message": f"缺少必备文件：{required}"}
            )

    active_company_names = sorted(
        {
            str(item.get("company")).strip()
            for item in tracked_files
            if item.get("material_scope") == "company"
            and str(item.get("company") or "").strip()
        }
    )
    company_dirs = discover_company_dirs()
    for company in active_company_names:
        folder = company_dirs.get(company)
        if not folder:
            findings.append(
                {
                    "severity": "critical",
                    "message": f"存在企业材料但缺少企业目录：{company}",
                }
            )
            continue
        for required in required_company_files(company, folder):
            if not required.exists():
                findings.append(
                    {"severity": "critical", "message": f"缺少企业标准页：{required}"}
                )

    unresolved_tracked = [
        item for item in tracked_files if item.get("material_scope") == "unresolved"
    ]
    unresolved_moc = (
        COMPANY_ROOT
        / UNRESOLVED_COMPANY_FOLDER
        / f"{company_moc_name(UNRESOLVED_COMPANY_NAME)}.md"
    )
    if unresolved_tracked and not unresolved_moc.exists():
        findings.append(
            {
                "severity": "high",
                "message": f"存在待识别材料但缺少待识别企业 MOC：{unresolved_moc}",
            }
        )

    for topic in REQUIRED_TOPICS:
        if len(md_by_stem.get(topic, [])) != 1:
            findings.append(
                {"severity": "critical", "message": f"专题页不存在或不唯一：{topic}"}
            )

    source_paths = [normalize_path(path) for path in source_files]
    tracked_paths = [
        normalize_path(item["path"]) for item in tracked_files if item.get("path")
    ]
    source_set = set(source_paths)
    tracked_set = set(tracked_paths)

    if len(source_paths) != len(tracked_paths):
        findings.append(
            {
                "severity": "critical",
                "message": f"源文件数与台账记录数不一致：source={len(source_paths)} tracked={len(tracked_paths)}",
            }
        )

    missing_from_tracked = sorted(source_set - tracked_set)
    extra_in_tracked = sorted(tracked_set - source_set)
    if missing_from_tracked:
        findings.append(
            {
                "severity": "critical",
                "message": f"存在未进入台账的源文件：{len(missing_from_tracked)} 个",
            }
        )
    if extra_in_tracked:
        findings.append(
            {
                "severity": "critical",
                "message": f"台账中存在失效或不存在的文件：{len(extra_in_tracked)} 个",
            }
        )

    duplicate_tracked = [
        path for path, count in Counter(tracked_paths).items() if count > 1
    ]
    if duplicate_tracked:
        findings.append(
            {
                "severity": "high",
                "message": f"台账中存在重复路径记录：{len(duplicate_tracked)} 个",
            }
        )

    invalid_ext = [
        item["path"] for item in tracked_files if item.get("extension") in SKIP_EXTS
    ]
    if invalid_ext:
        findings.append(
            {
                "severity": "critical",
                "message": f"台账错误纳入跳过文件：{len(invalid_ext)} 个",
            }
        )

    invalid_class = [
        item["path"]
        for item in tracked_files
        if item.get("classification") not in VALID_CLASSIFICATIONS
    ]
    if invalid_class:
        findings.append(
            {
                "severity": "high",
                "message": f"台账中存在非法分类：{len(invalid_class)} 个",
            }
        )

    invalid_project_root = [
        item["path"]
        for item in tracked_files
        if str(item.get("project_root") or "").strip() not in project_root_names
    ]
    if invalid_project_root:
        findings.append(
            {
                "severity": "high",
                "message": f"台账中存在非法项目目录标记：{len(invalid_project_root)} 个",
            }
        )

    invalid_source_zone = [
        item["path"]
        for item in tracked_files
        if item.get("source_zone") not in VALID_SOURCE_ZONES
    ]
    if invalid_source_zone:
        findings.append(
            {
                "severity": "high",
                "message": f"台账中存在非法来源分区：{len(invalid_source_zone)} 个",
            }
        )

    invalid_material_scope = [
        item["path"]
        for item in tracked_files
        if item.get("material_scope") not in VALID_MATERIAL_SCOPES
    ]
    if invalid_material_scope:
        findings.append(
            {
                "severity": "high",
                "message": f"台账中存在非法材料分流：{len(invalid_material_scope)} 个",
            }
        )

    invalid_scope_match_type = [
        item["path"]
        for item in tracked_files
        if item.get("scope_match_type") not in VALID_SCOPE_MATCH_TYPES
    ]
    if invalid_scope_match_type:
        findings.append(
            {
                "severity": "high",
                "message": f"台账中存在非法分流匹配方式：{len(invalid_scope_match_type)} 个",
            }
        )

    invalid_company_status = [
        item["path"]
        for item in tracked_files
        if item.get("company_status") not in VALID_COMPANY_STATUSES
    ]
    if invalid_company_status:
        findings.append(
            {
                "severity": "high",
                "message": f"台账中存在非法企业识别状态：{len(invalid_company_status)} 个",
            }
        )

    invalid_company = []
    invalid_shared_binding = []
    invalid_unresolved_binding = []
    for item in tracked_files:
        path = item.get("path")
        material_scope = item.get("material_scope")
        company = str(item.get("company") or "").strip()
        company_status = item.get("company_status")
        if material_scope == "shared":
            if company or company_status != "not_applicable":
                invalid_shared_binding.append(path)
            continue
        if material_scope == "company":
            if (
                not company
                or company not in valid_company_set
                or company == UNRESOLVED_COMPANY_NAME
            ):
                invalid_company.append(path)
            continue
        if material_scope == "unresolved":
            if company != UNRESOLVED_COMPANY_NAME:
                invalid_unresolved_binding.append(path)

    if invalid_company:
        findings.append(
            {
                "severity": "high",
                "message": f"台账中存在非法企业归属：{len(invalid_company)} 个",
            }
        )
    if invalid_shared_binding:
        findings.append(
            {
                "severity": "high",
                "message": f"共享材料错误绑定企业信息：{len(invalid_shared_binding)} 个",
            }
        )
    if invalid_unresolved_binding:
        findings.append(
            {
                "severity": "high",
                "message": f"待识别材料的企业标记不正确：{len(invalid_unresolved_binding)} 个",
            }
        )

    invalid_vault_path = [
        item["path"]
        for item in tracked_files
        if item.get("vault_path") and not Path(str(item["vault_path"])).exists()
    ]
    if invalid_vault_path:
        findings.append(
            {
                "severity": "high",
                "message": f"台账中存在失效的 vault_path：{len(invalid_vault_path)} 个",
            }
        )

    if actual_counts["content_notes"] < len(source_files):
        # 内容页数应不少于源文件数（每个源文件至少一个内容页；
        # 快照/审计记录型额外内容页属正常冗余，不要求严格相等）
        findings.append(
            {
                "severity": "critical",
                "message": f"内容页数量少于源文件数量：content={actual_counts['content_notes']} source={len(source_files)}",
            }
        )
    if placeholder_content:
        findings.append(
            {
                "severity": "high",
                "message": f"存在正文未创建完成的内容页：{len(placeholder_content)} 个",
            }
        )

    missing_content_from_meta = [
        item["path"] for item in tracked_files if not item.get("content_note")
    ]
    if missing_content_from_meta:
        findings.append(
            {
                "severity": "critical",
                "message": f"台账中存在未登记内容页的记录：{len(missing_content_from_meta)} 个",
            }
        )

    missing_content_page = [
        item["content_note"]
        for item in tracked_files
        if item.get("content_note") and item["content_note"].replace(".md", "") not in md_by_stem
    ]
    if missing_content_page:
        findings.append(
            {
                "severity": "critical",
                "message": f"台账登记的内容页不存在：{len(missing_content_page)} 个",
            }
        )

    broken_links: list[str] = []
    ambiguous_links: list[str] = []
    for path, text in md_texts.items():
        rel_parts = path.relative_to(VAULT_ROOT).parts
        if rel_parts[0] in LINK_SCAN_SKIP_TOPS or rel_parts[0] in project_root_names:
            # 备份区与项目源文件区（原始材料）不参与链接审查
            continue
        if len(rel_parts) == 1 and rel_parts[0] in ROOT_WORKFLOW_FILES:
            # 根目录工作流文档（含示例占位链接）不参与链接审查
            continue
        for target in extract_wikilinks(text):
            matched = md_by_stem.get(target, [])
            if len(matched) > 1:
                ambiguous_links.append(
                    f"{path.name} -> {target} ({len(matched)} matches)"
                )
            elif not link_target_exists(target, md_by_stem, attachment_names, VAULT_ROOT):
                broken_links.append(f"{path.name} -> {target}")

    if broken_links:
        findings.append(
            {"severity": "critical", "message": f"存在坏链接：{len(broken_links)} 个"}
        )
    if ambiguous_links:
        findings.append(
            {"severity": "high", "message": f"存在歧义链接：{len(ambiguous_links)} 个"}
        )

    total_index = VAULT_ROOT / "00 总索引" / "MOC-总索引.md"
    if total_index.exists():
        text = md_texts[total_index]
        expected_pairs = {
            "扫描原始文件数": len(source_files),
            "高价值来源笔记数": actual_counts["source_notes"],
            "内容页数": actual_counts["content_notes"],
            "批次证据笔记数": actual_counts["evidence_notes"],
            "共享知识层材料数": sum(
                1 for item in tracked_files if item.get("material_scope") == "shared"
            ),
            "企业材料数": sum(
                1 for item in tracked_files if item.get("material_scope") == "company"
            ),
            "待识别材料数": sum(
                1
                for item in tracked_files
                if item.get("material_scope") == "unresolved"
            ),
        }
        for label, expected in expected_pairs.items():
            page_value = parse_count(text, label)
            if page_value != expected:
                findings.append(
                    {
                        "severity": "high",
                        "message": f"总索引统计不一致：{label} 页面值={page_value} 实际值={expected}",
                    }
                )

    source_without_topic = []
    source_without_content = []
    source_without_moc = []
    source_without_company = []
    for path in [p for p in md_files if p.name.startswith("来源-")]:
        text = md_texts[path]
        links = extract_wikilinks(text)
        required_company_moc = expected_company_moc(text)
        if not any(link.startswith("专题-") for link in links):
            source_without_topic.append(path.name)
        if not any(link.startswith("内容-") for link in links):
            source_without_content.append(path.name)
        if not any(link.startswith("MOC-") for link in links):
            source_without_moc.append(path.name)
        if required_company_moc and required_company_moc not in links:
            source_without_company.append(path.name)

    if source_without_topic:
        findings.append(
            {
                "severity": "high",
                "message": f"存在未回链专题的来源笔记：{len(source_without_topic)} 个",
            }
        )
    if source_without_content:
        findings.append(
            {
                "severity": "high",
                "message": f"存在未链接内容页的来源笔记：{len(source_without_content)} 个",
            }
        )
    if source_without_moc:
        findings.append(
            {
                "severity": "high",
                "message": f"存在未回链 MOC 的来源笔记：{len(source_without_moc)} 个",
            }
        )
    if source_without_company:
        findings.append(
            {
                "severity": "high",
                "message": f"存在未回链企业 MOC 的来源笔记：{len(source_without_company)} 个",
            }
        )

    content_without_topic = []
    content_without_moc = []
    content_without_company = []
    for path in [p for p in md_files if p.name.startswith("内容-")]:
        text = md_texts[path]
        links = extract_wikilinks(text)
        required_company_moc = expected_company_moc(text)
        if not any(link.startswith("专题-") for link in links):
            content_without_topic.append(path.name)
        if not any(link.startswith("MOC-") for link in links):
            content_without_moc.append(path.name)
        if required_company_moc and required_company_moc not in links:
            content_without_company.append(path.name)

    if content_without_topic:
        findings.append(
            {
                "severity": "high",
                "message": f"存在未回链专题的内容页：{len(content_without_topic)} 个",
            }
        )
    if content_without_moc:
        findings.append(
            {
                "severity": "high",
                "message": f"存在未回链 MOC 的内容页：{len(content_without_moc)} 个",
            }
        )
    if content_without_company:
        findings.append(
            {
                "severity": "high",
                "message": f"存在未回链企业 MOC 的内容页：{len(content_without_company)} 个",
            }
        )

    evidence_without_company = []
    for path in [p for p in md_files if p.name.startswith("证据-")]:
        text = md_texts[path]
        links = extract_wikilinks(text)
        required_company_moc = expected_company_moc(text)
        if required_company_moc and required_company_moc not in links:
            evidence_without_company.append(path.name)
    if evidence_without_company:
        findings.append(
            {
                "severity": "high",
                "message": f"存在未回链企业 MOC 的证据页：{len(evidence_without_company)} 个",
            }
        )

    empty_directory_indexes = []
    for path in [p for p in md_files if p.name.startswith("目录索引-")]:
        if "内容-" not in md_texts[path]:
            empty_directory_indexes.append(path.name)
    if empty_directory_indexes:
        findings.append(
            {
                "severity": "high",
                "message": f"存在未列出内容页的目录索引：{len(empty_directory_indexes)} 个",
            }
        )

    empty_targets = [
        item["path"] for item in tracked_files if not item.get("note_targets")
    ]
    if empty_targets:
        findings.append(
            {
                "severity": "high",
                "message": f"存在未写 note_targets 的台账记录：{len(empty_targets)} 个",
            }
        )

    report = {
        "ok": not findings,
        "stats": {
            "source_files": len(source_files),
            "tracked_files": len(tracked_files),
            "project_roots": sorted(project_root_names),
            **actual_counts,
            "shared_files": sum(
                1 for item in tracked_files if item.get("material_scope") == "shared"
            ),
            "company_files": sum(
                1 for item in tracked_files if item.get("material_scope") == "company"
            ),
            "unresolved_files": sum(
                1
                for item in tracked_files
                if item.get("material_scope") == "unresolved"
            ),
            "broken_links": len(broken_links),
            "ambiguous_links": len(ambiguous_links),
            "placeholder_content": len(placeholder_content),
            "valid_companies": sorted(valid_company_set),
        },
        "findings": findings,
        "samples": {
            "missing_from_tracked": missing_from_tracked[:10],
            "extra_in_tracked": extra_in_tracked[:10],
            "broken_links": broken_links[:20],
            "ambiguous_links": ambiguous_links[:20],
            "missing_content_from_meta": missing_content_from_meta[:10],
            "missing_content_page": missing_content_page[:10],
            "source_without_content": source_without_content[:10],
            "content_without_topic": content_without_topic[:10],
            "placeholder_content": placeholder_content[:20],
            "source_without_company": source_without_company[:10],
            "content_without_company": content_without_company[:10],
            "evidence_without_company": evidence_without_company[:10],
            "invalid_project_root": invalid_project_root[:10],
            "invalid_source_zone": invalid_source_zone[:10],
            "invalid_material_scope": invalid_material_scope[:10],
            "invalid_scope_match_type": invalid_scope_match_type[:10],
            "invalid_company_status": invalid_company_status[:10],
            "invalid_shared_binding": invalid_shared_binding[:10],
            "invalid_unresolved_binding": invalid_unresolved_binding[:10],
        },
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
