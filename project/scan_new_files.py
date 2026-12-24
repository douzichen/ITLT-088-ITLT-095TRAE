from __future__ import annotations

import json
import os
import re
from datetime import datetime
from pathlib import Path


VAULT_ROOT = Path(
    os.environ.get("WIKI_VAULT_ROOT", r"E:\Obsidian\高新、研发费用加计扣除仓")
)
PROJECT_ROOT = Path(os.environ.get("WIKI_PROJECT_ROOT", str(VAULT_ROOT)))
META_PATH = VAULT_ROOT / ".meta" / "processed-files.json"
COMPANY_REGISTRY_PATH = VAULT_ROOT / ".meta" / "company-registry.json"

SKIP_EXTS = {".xlsx", ".xls", ".jpg", ".jpeg", ".png"}
SKIP_NAME_KEYWORDS = ["劳动合同", "借调协议", "借调合同"]
INTERNAL_SKIP_TOPS = {".trae", "docs", "scripts", "_rebuilt_vault", "__pycache__"}
ROOT_SKIP_FILES = {"README.md", "scan_new_files.py", "项目任务规则.md"}
SKIP_FILE_EXTS = {".pyc"}
TIME_FORMAT = "%Y-%m-%d %H:%M:%S"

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
DAILY_APPEND_DIR = "每日追加文件"
SOURCE_ZONE_STARTUP = "startup"
SOURCE_ZONE_DAILY = "daily_append"
UNRESOLVED_COMPANY_NAME = "待识别企业"

SHARED_SUBDIR_KEYWORDS = {
    "共享类",
    "共享资料",
    "共享知识层",
    "政策",
    "法规",
    "政策法规",
    "法规政策",
    "案例",
}
GENERIC_COMPANY_SUBDIRS = {"企业类", "企业资料", "公司资料"}
STARTUP_SHARED_TOPS = {"高新&研发"}
SHARED_NAME_KEYWORDS = [
    "政策",
    "法规",
    "办法",
    "工作指引",
    "指引",
    "案例",
    "核查",
    "申报",
]

COMPANY_CONFIGS: dict[str, dict[str, object]] = {}


def normalize_path(value: str | Path) -> str:
    return str(Path(value)).replace("/", "\\")


def read_json(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_ledger() -> dict[str, object]:
    if not META_PATH.exists():
        return {}
    return read_json(META_PATH)


def parse_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.strptime(value, TIME_FORMAT)
    except ValueError:
        return None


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


def load_company_registry() -> dict[str, dict[str, object]]:
    if not COMPANY_REGISTRY_PATH.exists():
        return {}

    payload = read_json(COMPANY_REGISTRY_PATH)
    registry: dict[str, dict[str, object]] = {}
    for raw_entry in payload.get("companies", []):
        if not isinstance(raw_entry, dict):
            continue
        company_name = str(raw_entry.get("company_name", "")).strip()
        if not company_name or company_name == UNRESOLVED_COMPANY_NAME:
            continue
        registry[company_name] = {
            "company_name": company_name,
            "project_folder": str(raw_entry.get("project_folder") or "").strip(),
            "folder_name": str(raw_entry.get("folder_name") or company_name).strip()
            or company_name,
            "aliases": sorted(
                {
                    alias.strip()
                    for alias in raw_entry.get("aliases", [])
                    if isinstance(alias, str) and alias.strip()
                }
            ),
            "keywords": sorted(
                {
                    keyword.strip()
                    for keyword in raw_entry.get("keywords", [])
                    if isinstance(keyword, str) and keyword.strip()
                }
            ),
        }
    return registry


def discover_company_folders() -> dict[str, dict[str, object]]:
    company_root = VAULT_ROOT / "05 企业专区"
    if not company_root.exists():
        return {}

    results: dict[str, dict[str, object]] = {}
    for path in sorted(company_root.iterdir()):
        if not path.is_dir():
            continue
        if path.name == "00 待识别企业":
            continue
        results[path.name] = {
            "company_name": path.name,
            "project_folder": "",
            "folder_name": path.name,
            "aliases": [],
            "keywords": [],
        }
    return results


def get_company_configs() -> dict[str, dict[str, object]]:
    global COMPANY_CONFIGS
    if COMPANY_CONFIGS:
        return COMPANY_CONFIGS

    configs = discover_company_folders()
    for company_name, entry in load_company_registry().items():
        if company_name in configs:
            merged = dict(configs[company_name])
            merged["project_folder"] = entry["project_folder"]
            merged["folder_name"] = entry["folder_name"]
            merged["aliases"] = entry["aliases"]
            merged["keywords"] = entry["keywords"]
            configs[company_name] = merged
        else:
            configs[company_name] = entry
    COMPANY_CONFIGS = configs
    return COMPANY_CONFIGS


def real_company_names() -> list[str]:
    return sorted(get_company_configs())


def default_company_for_project(project_name: str) -> str | None:
    for company, meta in get_company_configs().items():
        project_folder = str(meta.get("project_folder") or "").strip()
        if project_folder and project_folder == project_name:
            return company

    simplified = re.sub(r"^\d{4}", "", project_name).strip(" -_")
    for company, meta in get_company_configs().items():
        tokens = [
            company,
            str(meta.get("folder_name") or company),
            *meta.get("aliases", []),
        ]
        if any(
            isinstance(token, str) and token and token in simplified for token in tokens
        ):
            return company
    return None


def source_zone_for_rel(rel_path: Path) -> str:
    return (
        SOURCE_ZONE_DAILY
        if rel_path.parts and rel_path.parts[0] == DAILY_APPEND_DIR
        else SOURCE_ZONE_STARTUP
    )


def material_scope_text(project_name: str, rel_path: Path) -> str:
    parts = [project_name, str(rel_path), rel_path.name, rel_path.stem, *rel_path.parts]
    return " ".join(parts)


def company_marker_tokens(project_name: str) -> list[str]:
    tokens = [project_name]
    for meta in get_company_configs().values():
        for token in [
            meta.get("company_name"),
            meta.get("folder_name"),
            *meta.get("aliases", []),
        ]:
            if isinstance(token, str) and token.strip():
                tokens.append(token.strip())
    return sorted(set(tokens))


def company_match_text(project_name: str, rel_path: Path) -> str:
    parts = [project_name, str(rel_path), rel_path.name, rel_path.stem, *rel_path.parts]
    return " ".join(parts)


def match_company(project_name: str, rel_path: Path) -> dict[str, object]:
    text = company_match_text(project_name, rel_path)
    candidates: list[str] = []

    for company in real_company_names():
        meta = get_company_configs()[company]
        project_folder = str(meta.get("project_folder") or "").strip()
        folder_name = str(meta.get("folder_name") or company)
        if project_folder and project_folder == project_name:
            return {
                "company": company,
                "company_status": "matched",
                "company_match_type": "project_folder",
                "candidate_companies": [company],
            }
        if company in text or folder_name in text:
            return {
                "company": company,
                "company_status": "matched",
                "company_match_type": "directory",
                "candidate_companies": [company],
            }

    for company in real_company_names():
        meta = get_company_configs()[company]
        tokens = [
            token
            for token in [*meta.get("aliases", []), *meta.get("keywords", [])]
            if isinstance(token, str) and token.strip()
        ]
        if any(token in text for token in tokens):
            return {
                "company": company,
                "company_status": "alias_matched",
                "company_match_type": "alias",
                "candidate_companies": [company],
            }
        if any(token in text for token in tokens[:3]):
            candidates.append(company)

    return {
        "company": UNRESOLVED_COMPANY_NAME,
        "company_status": "unresolved",
        "company_match_type": "unresolved",
        "candidate_companies": candidates[:5],
    }


def resolve_material_context(project_name: str, rel_path: Path) -> dict[str, object]:
    source_zone = source_zone_for_rel(rel_path)
    top_name = rel_path.parts[0] if rel_path.parts else ""
    daily_subdir = (
        rel_path.parts[1]
        if source_zone == SOURCE_ZONE_DAILY and len(rel_path.parts) > 1
        else ""
    )
    joined = material_scope_text(project_name, rel_path)
    project_company = default_company_for_project(project_name)
    company_result = match_company(project_name, rel_path)

    if source_zone == SOURCE_ZONE_DAILY:
        if daily_subdir in SHARED_SUBDIR_KEYWORDS or any(
            keyword in daily_subdir for keyword in SHARED_SUBDIR_KEYWORDS
        ):
            return {
                "source_zone": source_zone,
                "material_scope": "shared",
                "scope_match_type": "subdirectory",
                "company": "",
                "company_status": "not_applicable",
                "company_match_type": "shared",
                "candidate_companies": [],
            }
        if daily_subdir in GENERIC_COMPANY_SUBDIRS and project_company:
            return {
                "source_zone": source_zone,
                "material_scope": "company",
                "scope_match_type": "subdirectory",
                "company": project_company,
                "company_status": "matched",
                "company_match_type": "project_folder",
                "candidate_companies": [project_company],
            }
        if company_result["company"] != UNRESOLVED_COMPANY_NAME:
            return {
                "source_zone": source_zone,
                "material_scope": "company",
                "scope_match_type": "company_registry",
                **company_result,
            }
        if any(keyword in joined for keyword in SHARED_NAME_KEYWORDS):
            return {
                "source_zone": source_zone,
                "material_scope": "shared",
                "scope_match_type": "filename_keyword",
                "company": "",
                "company_status": "not_applicable",
                "company_match_type": "shared",
                "candidate_companies": [],
            }
        return {
            "source_zone": source_zone,
            "material_scope": "unresolved",
            "scope_match_type": "fallback_unresolved",
            **company_result,
        }

    if top_name in STARTUP_SHARED_TOPS:
        return {
            "source_zone": source_zone,
            "material_scope": "shared",
            "scope_match_type": "subdirectory",
            "company": "",
            "company_status": "not_applicable",
            "company_match_type": "shared",
            "candidate_companies": [],
        }
    if any(keyword in rel_path.name for keyword in SHARED_NAME_KEYWORDS) and not any(
        token in rel_path.name for token in company_marker_tokens(project_name)
    ):
        return {
            "source_zone": source_zone,
            "material_scope": "shared",
            "scope_match_type": "filename_keyword",
            "company": "",
            "company_status": "not_applicable",
            "company_match_type": "shared",
            "candidate_companies": [],
        }
    if company_result["company"] != UNRESOLVED_COMPANY_NAME:
        return {
            "source_zone": source_zone,
            "material_scope": "company",
            "scope_match_type": "company_registry",
            **company_result,
        }
    if project_company:
        return {
            "source_zone": source_zone,
            "material_scope": "company",
            "scope_match_type": "project_root",
            "company": project_company,
            "company_status": "matched",
            "company_match_type": "project_folder",
            "candidate_companies": [project_company],
        }
    return {
        "source_zone": source_zone,
        "material_scope": "unresolved",
        "scope_match_type": "fallback_unresolved",
        **company_result,
    }


def main() -> None:
    ledger = load_ledger()
    tracked_paths = {
        normalize_path(item["path"])
        for item in ledger.get("files", [])
        if isinstance(item, dict) and item.get("path")
    }
    last_successful_run_at = parse_time(
        str(ledger.get("last_successful_run_at") or "").strip() or None
    )
    results: list[dict[str, object]] = []

    for project_root in discover_project_roots():
        project_name = project_root.name
        for path in sorted(project_root.rglob("*")):
            if not path.is_file():
                continue
            rel_path = path.relative_to(project_root)
            if should_skip(rel_path):
                continue

            full_path = normalize_path(path)
            if full_path in tracked_paths:
                continue

            try:
                stat = path.stat()
            except OSError:
                continue

            creation_time = datetime.fromtimestamp(stat.st_ctime)
            last_write_time = datetime.fromtimestamp(stat.st_mtime)
            candidate_time = max(creation_time, last_write_time)
            if (
                last_successful_run_at is not None
                and candidate_time <= last_successful_run_at
            ):
                continue

            material_result = resolve_material_context(project_name, rel_path)
            results.append(
                {
                    "path": full_path,
                    "project_root": project_name,
                    "relative_path": str(rel_path),
                    "name": path.name,
                    "extension": path.suffix.lower(),
                    "size": stat.st_size,
                    "creation_time": creation_time.strftime(TIME_FORMAT),
                    "last_write_time": last_write_time.strftime(TIME_FORMAT),
                    "selection_basis": (
                        "since_last_successful_run"
                        if last_successful_run_at
                        else "not_tracked_fallback"
                    ),
                    "source_zone": material_result["source_zone"],
                    "material_scope": material_result["material_scope"],
                    "scope_match_type": material_result["scope_match_type"],
                    "company": material_result["company"],
                    "company_status": material_result["company_status"],
                    "company_match_type": material_result["company_match_type"],
                    "candidate_companies": material_result["candidate_companies"],
                }
            )

    results.sort(key=lambda item: (str(item["project_root"]), str(item["path"])))
    print(f"LAST_SUCCESSFUL_RUN_AT={ledger.get('last_successful_run_at', 'NONE')}")
    print(f"PROJECT_ROOT_MODE={normalize_path(PROJECT_ROOT)}")
    print(f"FOUND={len(results)}")
    for result in results:
        line_payload = dict(result)
        line_payload["candidate_companies"] = ",".join(str(item) for item in result["candidate_companies"])
        print(
            "FILE|{project_root}|{source_zone}|{material_scope}|{scope_match_type}|{company}|{company_status}|{company_match_type}|{name}|{extension}|{creation_time}|{last_write_time}|{size}|{selection_basis}|{relative_path}|{candidate_companies}|{path}".format(
                **line_payload,
            )
        )


if __name__ == "__main__":
    main()
