from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import zipfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from docx import Document
from pypdf import PdfReader
from pptx import Presentation


VAULT_ROOT = Path(
    os.environ.get("WIKI_VAULT_ROOT", r"E:\Obsidian\高新、研发费用加计扣除仓")
)
PROJECT_ROOT = Path(os.environ.get("WIKI_PROJECT_ROOT", str(VAULT_ROOT)))
META_PATH = VAULT_ROOT / ".meta" / "processed-files.json"
COMPANY_REGISTRY_PATH = VAULT_ROOT / ".meta" / "company-registry.json"
PDF_OCR_CACHE_INDEX_PATH = VAULT_ROOT / ".meta" / "pdf-ocr-cache-index.json"
PDF_OCR_CACHE_DIR = VAULT_ROOT / ".meta" / "pdf-ocr-cache"
PDF_OCR_TEMP_ROOT = Path(
    os.environ.get("WIKI_PDF_OCR_TEMP_ROOT", str(VAULT_ROOT / ".meta" / "pdf-ocr-tmp"))
)

SKIP_EXTS = {".xlsx", ".xls", ".jpg", ".jpeg", ".png"}
INTERNAL_SKIP_TOPS = {".trae", "docs", "scripts", "_rebuilt_vault", "__pycache__"}
ROOT_SKIP_FILES = {"README.md", "scan_new_files.py", "项目任务规则.md"}
SKIP_NAME_KEYWORDS = ["劳动合同", "借调协议", "借调合同"]
VAULT_SKIP_TOPS = {
    ".meta",
    ".obsidian",
    ".codebuddy",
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
MATERIAL_SCOPES = {"shared", "company", "unresolved"}
PDF_TEXT_MIN_LEN = int(os.environ.get("WIKI_PDF_TEXT_MIN_LEN", "80"))
PDF_OCR_MAX_PAGES = int(os.environ.get("WIKI_PDF_OCR_MAX_PAGES", "25"))
PDF_OCR_MAX_MB = int(os.environ.get("WIKI_PDF_OCR_MAX_MB", "30"))
PDF_OCR_TIMEOUT = int(os.environ.get("WIKI_PDF_OCR_TIMEOUT", "180"))
PDF_OCR_CACHE_INDEX: dict[str, dict[str, object]] | None = None

LAYER_ORDER = {
    "01": "法规政策与案例",
    "02": "企业研发费用加计扣除问题",
    "03": "高新复审",
    "04": "合规指导",
}

LAYER_PATHS = {
    "01": VAULT_ROOT / "01 法规政策与案例",
    "02": VAULT_ROOT / "02 企业研发费用加计扣除问题",
    "03": VAULT_ROOT / "03 高新复审",
    "04": VAULT_ROOT / "04 合规指导",
}

MOC_PATHS = {
    "01": LAYER_PATHS["01"] / "MOC-法规政策与案例.md",
    "02": LAYER_PATHS["02"] / "MOC-企业研发费用加计扣除问题.md",
    "03": LAYER_PATHS["03"] / "MOC-高新复审.md",
    "04": LAYER_PATHS["04"] / "MOC-合规指导.md",
}

TOPIC_DEFS = {
    "专题-研发费用加计扣除法规": {
        "layer": "01",
        "desc": "归集研发费用加计扣除的政策、公告、适用边界和操作口径。",
    },
    "专题-高新技术企业认定法规": {
        "layer": "01",
        "desc": "归集高新技术企业认定、高新技术领域和复审相关法规依据。",
    },
    "专题-典型案例与核查要点": {
        "layer": "01",
        "desc": "归集政策案例、申报技巧、现场核查和风险指标材料。",
    },
    "专题-企业研发费用加计扣除常见问题": {
        "layer": "02",
        "desc": "归集企业在研发费用加计扣除中的问题、汇报和判断分析材料。",
    },
    "专题-借调与外聘研发人员": {
        "layer": "02",
        "desc": "归集借调、外聘、人工成本、薪酬和人员归属相关材料。",
    },
    "专题-委外研发与合同备案": {
        "layer": "02",
        "desc": "归集委外研发、合同备案、技术开发合同和验收相关材料。",
    },
    "专题-创新性说明与项目答复": {
        "layer": "02",
        "desc": "归集创新说明、项目概况、问询回复和先进性论证材料。",
    },
    "专题-高新复审总体资料地图": {
        "layer": "03",
        "desc": "归集高新复审所需的总体资料结构、入口和勾稽关系。",
    },
    "专题-专项报告与财务说明": {
        "layer": "03",
        "desc": "归集专项审计报告、财务情况说明书和高新收入费用说明材料。",
    },
    "专题-抽凭与发票附件": {
        "layer": "03",
        "desc": "归集研发费用抽凭、会计凭证、发票及其附件。",
    },
    "专题-企业合规整改框架": {
        "layer": "04",
        "desc": "归集整改框架、管理建议、合规报告和内部管控材料。",
    },
    "专题-研发证据链与资料清单": {
        "layer": "04",
        "desc": "归集研发证据链、资料清单、材料收集和留痕要求。",
    },
    "专题-制度与操作规范": {
        "layer": "04",
        "desc": "归集操作规范、制度模板、预算和内部执行标准。",
    },
}

SOURCE_LAYER_DIRS = {
    "01": VAULT_ROOT / "90 来源材料索引" / "法规政策与案例",
    "02": VAULT_ROOT / "90 来源材料索引" / "企业研发费用加计扣除问题",
    "03": VAULT_ROOT / "90 来源材料索引" / "高新复审",
    "04": VAULT_ROOT / "90 来源材料索引" / "合规指导",
}

CONTENT_LAYER_DIRS = {
    "01": VAULT_ROOT / "91 内容页" / "法规政策与案例",
    "02": VAULT_ROOT / "91 内容页" / "企业研发费用加计扣除问题",
    "03": VAULT_ROOT / "91 内容页" / "高新复审",
    "04": VAULT_ROOT / "91 内容页" / "合规指导",
}

DIRECTORY_INDEX_DIR = VAULT_ROOT / "90 来源材料索引" / "目录索引"
TOTAL_INDEX_DIR = VAULT_ROOT / "00 总索引"
BRIDGE_DIR = TOTAL_INDEX_DIR / "桥接主题"
COMPANY_ROOT = VAULT_ROOT / "05 企业专区"
COMPANY_INDEX_PATH = COMPANY_ROOT / "MOC-企业索引.md"
UNRESOLVED_COMPANY_NAME = "待识别企业"
UNRESOLVED_COMPANY_FOLDER = "00 待识别企业"
COMPANY_STATUSES = {"matched", "alias_matched", "unresolved", "not_applicable"}
COMPANY_CONFIGS: dict[str, dict[str, object]] = {}

COMPANY_PAGE_TITLES = {
    "profile": "企业-{company}-业务背景与主体信息",
    "data": "企业-{company}-资料与数据地图",
    "risk": "企业-{company}-税务问题与风险",
    "plan": "企业-{company}-合规方案与顾问输出",
}


def default_company_entry(
    company_name: str, folder_name: str | None = None
) -> dict[str, object]:
    resolved_folder = folder_name or company_name
    return {
        "company_name": company_name,
        "folder_name": resolved_folder,
        "project_folder": "",
        "aliases": [],
        "keywords": [],
        "status": "active",
        "folder": COMPANY_ROOT / resolved_folder,
    }


def unresolved_company_entry() -> dict[str, object]:
    return {
        "company_name": UNRESOLVED_COMPANY_NAME,
        "folder_name": UNRESOLVED_COMPANY_FOLDER,
        "project_folder": "",
        "aliases": [],
        "keywords": [],
        "status": "system",
        "folder": COMPANY_ROOT / UNRESOLVED_COMPANY_FOLDER,
    }


def read_json_file(path: Path) -> dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def normalize_windows_path(path: Path) -> str:
    return str(path.resolve()).replace("/", "\\").lower()


def file_signature(path: Path) -> dict[str, object]:
    stat = path.stat()
    return {
        "size": stat.st_size,
        "mtime": int(stat.st_mtime),
    }


def load_pdf_ocr_cache_index() -> dict[str, dict[str, object]]:
    global PDF_OCR_CACHE_INDEX
    if PDF_OCR_CACHE_INDEX is not None:
        return PDF_OCR_CACHE_INDEX
    if not PDF_OCR_CACHE_INDEX_PATH.exists():
        PDF_OCR_CACHE_INDEX = {}
        return PDF_OCR_CACHE_INDEX
    try:
        payload = read_json_file(PDF_OCR_CACHE_INDEX_PATH)
        cache = payload.get("files", {})
        PDF_OCR_CACHE_INDEX = cache if isinstance(cache, dict) else {}
    except Exception:
        PDF_OCR_CACHE_INDEX = {}
    return PDF_OCR_CACHE_INDEX


def save_pdf_ocr_cache_index() -> None:
    payload = {
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "files": load_pdf_ocr_cache_index(),
    }
    PDF_OCR_CACHE_INDEX_PATH.parent.mkdir(parents=True, exist_ok=True)
    PDF_OCR_CACHE_INDEX_PATH.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def pdf_ocr_cache_text_path(path: Path) -> Path:
    key = hashlib.md5(normalize_windows_path(path).encode("utf-8")).hexdigest()
    return PDF_OCR_CACHE_DIR / f"{key}.txt"


def get_cached_pdf_ocr(path: Path) -> dict[str, object] | None:
    key = normalize_windows_path(path)
    cache = load_pdf_ocr_cache_index()
    entry = cache.get(key)
    if not isinstance(entry, dict):
        return None
    signature = file_signature(path)
    if (
        entry.get("size") != signature["size"]
        or entry.get("mtime") != signature["mtime"]
    ):
        return None
    status = str(entry.get("status") or "")
    if status == "success":
        text_path = Path(str(entry.get("text_path") or ""))
        if not text_path.exists():
            return None
        return {
            **entry,
            "text": text_path.read_text(encoding="utf-8", errors="ignore"),
        }
    return entry


def update_pdf_ocr_cache(
    path: Path,
    *,
    status: str,
    text: str = "",
    page_count: int = 0,
    reason: str = "",
) -> None:
    key = normalize_windows_path(path)
    signature = file_signature(path)
    cache = load_pdf_ocr_cache_index()
    entry: dict[str, object] = {
        "status": status,
        "size": signature["size"],
        "mtime": signature["mtime"],
        "page_count": page_count,
        "reason": reason,
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
    text_path = pdf_ocr_cache_text_path(path)
    if status == "success" and text:
        PDF_OCR_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        text_path.write_text(text, encoding="utf-8")
        entry["text_path"] = str(text_path)
    cache[key] = entry
    save_pdf_ocr_cache_index()


def load_company_registry() -> dict[str, dict[str, object]]:
    if not COMPANY_REGISTRY_PATH.exists():
        return {}

    payload = read_json_file(COMPANY_REGISTRY_PATH)
    entries = payload.get("companies", [])
    registry: dict[str, dict[str, object]] = {}
    for raw_entry in entries:
        if not isinstance(raw_entry, dict):
            continue
        company_name = str(raw_entry.get("company_name", "")).strip()
        if not company_name or company_name == UNRESOLVED_COMPANY_NAME:
            continue
        folder_name = (
            str(raw_entry.get("folder_name") or company_name).strip() or company_name
        )
        entry = default_company_entry(company_name, folder_name)
        entry["project_folder"] = str(raw_entry.get("project_folder") or "").strip()
        entry["aliases"] = sorted(
            {
                alias.strip()
                for alias in raw_entry.get("aliases", [])
                if isinstance(alias, str) and alias.strip()
            }
        )
        entry["keywords"] = sorted(
            {
                keyword.strip()
                for keyword in raw_entry.get("keywords", [])
                if isinstance(keyword, str) and keyword.strip()
            }
        )
        entry["status"] = str(raw_entry.get("status") or "active")
        registry[company_name] = entry
    return registry


def discover_company_folders() -> dict[str, dict[str, object]]:
    if not COMPANY_ROOT.exists():
        return {}

    discovered: dict[str, dict[str, object]] = {}
    for path in sorted(COMPANY_ROOT.iterdir()):
        if not path.is_dir():
            continue
        if path.name == UNRESOLVED_COMPANY_FOLDER:
            continue
        discovered[path.name] = default_company_entry(path.name, path.name)
    return discovered


def get_company_configs() -> dict[str, dict[str, object]]:
    global COMPANY_CONFIGS
    if COMPANY_CONFIGS:
        return COMPANY_CONFIGS

    configs = discover_company_folders()
    for company_name, entry in load_company_registry().items():
        if company_name in configs:
            merged = dict(configs[company_name])
            merged["project_folder"] = entry["project_folder"]
            merged["aliases"] = entry["aliases"]
            merged["keywords"] = entry["keywords"]
            merged["status"] = entry["status"]
            merged["folder_name"] = entry["folder_name"]
            merged["folder"] = COMPANY_ROOT / str(entry["folder_name"])
            configs[company_name] = merged
        else:
            configs[company_name] = entry

    configs[UNRESOLVED_COMPANY_NAME] = unresolved_company_entry()
    COMPANY_CONFIGS = configs
    return COMPANY_CONFIGS


def company_config(company: str) -> dict[str, object]:
    configs = get_company_configs()
    if company not in configs:
        configs[company] = default_company_entry(company)
    return configs[company]


def real_company_names() -> list[str]:
    return [name for name in get_company_configs() if name != UNRESOLVED_COMPANY_NAME]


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


def project_root_name(path: Path) -> str:
    return path.name


def default_company_for_project(project_name: str) -> str | None:
    for company, meta in get_company_configs().items():
        if company == UNRESOLVED_COMPANY_NAME:
            continue
        project_folder = str(meta.get("project_folder") or "").strip()
        if project_folder and project_folder == project_name:
            return company

    simplified = re.sub(r"^\d{4}", "", project_name).strip(" -_")
    for company, meta in get_company_configs().items():
        if company == UNRESOLVED_COMPANY_NAME:
            continue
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


def material_scope_text(project_name: str, rel_path: Path) -> str:
    parts = [project_name, str(rel_path), rel_path.name, rel_path.stem, *rel_path.parts]
    return " ".join(parts)


def source_zone_for_rel(rel_path: Path) -> str:
    return (
        SOURCE_ZONE_DAILY
        if rel_path.parts and rel_path.parts[0] == DAILY_APPEND_DIR
        else SOURCE_ZONE_STARTUP
    )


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


HIGH_VALUE_KEYWORDS = [
    "办法",
    "指引",
    "工作指引",
    "政策",
    "重点支持",
    "诊断",
    "框架报告",
    "管理建议",
    "调查问卷",
    "专项审计报告",
    "专项报告",
    "财务情况说明书",
    "技术开发合同",
    "验收报告",
    "创新说明",
    "技术指标验证",
    "成果说明",
    "答复",
    "回复",
    "操作规范",
    "证据链",
    "合规",
    "汇报",
    "判断标准",
]

BRIDGE_TOPICS = {
    "研发费用加计扣除": ["专题-研发费用加计扣除法规"],
    "高新技术企业认定": ["专题-高新技术企业认定法规"],
    "高新技术企业认定管理工作指引": ["专题-高新技术企业认定法规"],
    "财税〔2015〕119号政策解读": ["专题-研发费用加计扣除法规"],
    "研发费用加计扣除实操指南": [
        "专题-研发费用加计扣除法规",
        "专题-企业研发费用加计扣除常见问题",
    ],
    "IPO发行类第9号指引": ["专题-典型案例与核查要点", "专题-企业合规整改框架"],
    "税务申报表填写规范": ["专题-企业合规整改框架", "专题-制度与操作规范"],
    "借调人员": ["专题-借调与外聘研发人员"],
    "外聘研发人员": ["专题-借调与外聘研发人员"],
    "外服代发工资": ["专题-借调与外聘研发人员", "专题-企业合规整改框架"],
    "社保公积金代缴": ["专题-借调与外聘研发人员", "专题-企业合规整改框架"],
    "合同链": ["专题-委外研发与合同备案", "专题-研发证据链与资料清单"],
    "工资链": ["专题-借调与外聘研发人员", "专题-研发证据链与资料清单"],
    "个税链": ["专题-借调与外聘研发人员", "专题-企业合规整改框架"],
    "社保公积金链": ["专题-借调与外聘研发人员", "专题-企业合规整改框架"],
    "付款链": ["专题-委外研发与合同备案", "专题-研发证据链与资料清单"],
    "发票链": ["专题-委外研发与合同备案", "专题-抽凭与发票附件"],
    "研发证据链": ["专题-研发证据链与资料清单"],
    "成本结算": ["专题-委外研发与合同备案", "专题-企业合规整改框架"],
    "企业所得税税前扣除": ["专题-企业合规整改框架"],
    "工资薪金税前扣除": ["专题-企业合规整改框架", "专题-借调与外聘研发人员"],
    "增值税发票": ["专题-委外研发与合同备案", "专题-抽凭与发票附件"],
    "年度匹配": ["专题-专项报告与财务说明", "专题-研发证据链与资料清单"],
    "跨年度匹配": ["专题-专项报告与财务说明", "专题-研发证据链与资料清单"],
    "研发与非研发分摊": [
        "专题-研发费用加计扣除法规",
        "专题-企业研发费用加计扣除常见问题",
    ],
    "重复列支": ["专题-企业合规整改框架"],
    "重复抵扣": ["专题-企业合规整改框架"],
    "关联交易": ["专题-企业合规整改框架"],
    "加计扣除口径": ["专题-研发费用加计扣除法规"],
    "高企口径": ["专题-高新技术企业认定法规"],
}


def ensure_dirs() -> None:
    for base in [
        TOTAL_INDEX_DIR,
        COMPANY_ROOT,
        DIRECTORY_INDEX_DIR,
        *LAYER_PATHS.values(),
        *SOURCE_LAYER_DIRS.values(),
        *CONTENT_LAYER_DIRS.values(),
        *(Path(meta["folder"]) for meta in get_company_configs().values()),
        BRIDGE_DIR,
        VAULT_ROOT / ".meta",
        PDF_OCR_CACHE_DIR,
        PDF_OCR_TEMP_ROOT,
    ]:
        base.mkdir(parents=True, exist_ok=True)


def clean_generated_outputs() -> None:
    for base in [
        TOTAL_INDEX_DIR,
        COMPANY_ROOT,
        *LAYER_PATHS.values(),
        VAULT_ROOT / "90 来源材料索引",
        VAULT_ROOT / "91 内容页",
    ]:
        if base.exists():
            shutil.rmtree(base)


def slugify_name(text: str, limit: int = 80) -> str:
    clean = re.sub(r"[\[\]<>:\"/\\|?*#\n\r\t]", " ", text)
    clean = re.sub(r"\s+", " ", clean).strip().rstrip(".")
    if not clean:
        clean = "未命名材料"
    return clean[:limit].strip()


def short_hash(text: str) -> str:
    return hashlib.md5(text.encode("utf-8")).hexdigest()[:8]


def company_moc_name(company: str) -> str:
    return f"MOC-{company}"


def company_moc_path(company: str) -> Path:
    return Path(company_config(company)["folder"]) / f"{company_moc_name(company)}.md"


def company_page_name(company: str, page_type: str) -> str:
    return COMPANY_PAGE_TITLES[page_type].format(company=company)


def company_page_path(company: str, page_type: str) -> Path:
    return (
        Path(company_config(company)["folder"])
        / f"{company_page_name(company, page_type)}.md"
    )


def detect_year(text: str) -> str | None:
    match = re.search(r"(20\d{2})", text)
    return match.group(1) if match else None


def normalize_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = text.replace("\u3000", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def build_frontmatter(mapping: dict[str, object]) -> str:
    lines = ["---"]
    for key, value in mapping.items():
        if isinstance(value, list):
            lines.append(f"{key}:")
            for item in value:
                lines.append(f"  - {item}")
        else:
            lines.append(f"{key}: {value}")
    lines.append("---")
    return "\n".join(lines)


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")


def should_skip_file(rel_path: Path) -> bool:
    # P4 根因修复：备份/隐藏目录可能出现在任意层级（如 <项目目录>\.codebuddy\hash_url_backup），
    # 仅检查 parts[0] 会把备份区当源材料，导致批量派生重复页
    if any(part in INTERNAL_SKIP_TOPS or part in {".codebuddy", ".obsidian", ".meta"} for part in rel_path.parts[:-1]):
        return True
    if rel_path.parts and rel_path.parts[0] in INTERNAL_SKIP_TOPS:
        return True
    if len(rel_path.parts) == 1 and rel_path.name in ROOT_SKIP_FILES:
        return True
    if rel_path.suffix.lower() in SKIP_EXTS:
        return True
    name = rel_path.name
    if any(keyword in name for keyword in SKIP_NAME_KEYWORDS):
        return True
    return False


def relative_md_link(from_path: Path, target_path: Path, label: str) -> str:
    rel = os.path.relpath(target_path, start=from_path.parent)
    rel = rel.replace("\\", "/")
    return f"[{label}](<{rel}>)"


def relative_obsidian_embed(from_path: Path, target_path: Path) -> str:
    rel = os.path.relpath(target_path, start=from_path.parent)
    rel = rel.replace("\\", "/")
    return f"![](<{rel}>)"


def note_company_tags(info: dict[str, object]) -> list[str]:
    material_scope = str(info["material_scope"])
    tags = [material_scope]
    company = str(info.get("company") or "")
    if material_scope == "company" and company:
        tags.append(company)
    elif material_scope == "unresolved":
        tags.append(UNRESOLVED_COMPANY_NAME)
    return tags


def scope_label(info: dict[str, object]) -> str:
    material_scope = str(info["material_scope"])
    if material_scope == "shared":
        return "共享知识层"
    if material_scope == "company":
        return f"企业专区：{info['company']}"
    return "待识别企业"


def company_moc_link(info: dict[str, object]) -> str | None:
    material_scope = str(info["material_scope"])
    company = str(info.get("company") or "")
    if material_scope == "company" and company:
        return company_moc_name(company)
    if material_scope == "unresolved":
        return company_moc_name(UNRESOLVED_COMPANY_NAME)
    return None


def company_scope_entry(info: dict[str, object]) -> str:
    moc_link = company_moc_link(info)
    if moc_link:
        return f"- 上级：[[{moc_link}]]"
    return "- 上级：共享知识层（无企业 MOC）"


def company_scope_backlink(info: dict[str, object]) -> str:
    # P3：企业 MOC 已在入口区以“上级”标签列出，导航区不再重复
    return ""


def note_frontmatter_fields(
    info: dict[str, object], title: str, note_type: str, extra_tags: list[str]
) -> dict[str, object]:
    effective_source_path = (
        Path(info["vault_file_path"])
        if info.get("vault_file_path")
        else Path(info["path"])
    )
    mapping: dict[str, object] = {
        "title": title,
        "tags": [
            note_type,
            LAYER_ORDER[str(info["layer"])],
            *note_company_tags(info),
            *extra_tags,
        ],
        "type": note_type,
        "layer": LAYER_ORDER[str(info["layer"])],
        "project_root": info["project_root"],
        "source_zone": info["source_zone"],
        "material_scope": info["material_scope"],
        "scope_match_type": info["scope_match_type"],
        "status": "active",
        "source_path": str(effective_source_path.as_posix()).replace("/", "\\"),
    }
    company = str(info.get("company") or "")
    if company:
        mapping["company"] = company
    if info.get("company_status"):
        mapping["company_status"] = info["company_status"]
    return mapping


def extract_docx_text(path: Path) -> str:
    doc = Document(path)
    parts = []
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)
    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    return normalize_text("\n\n".join(parts))


def extract_pdf_text(path: Path) -> tuple[str, str]:
    reader = PdfReader(str(path))
    page_count = len(reader.pages)
    chunks = []
    for page in reader.pages:
        chunks.append(page.extract_text() or "")
    text = normalize_text("\n\n".join(chunks))
    if len(text) >= PDF_TEXT_MIN_LEN:
        return text, "full"
    if os.environ.get("WIKI_PDF_OCR", "1") == "0":
        return text, "pdf_ocr_disabled"

    cached = get_cached_pdf_ocr(path)
    if cached:
        cached_status = str(cached.get("status") or "")
        if cached_status == "success":
            cached_text = normalize_text(str(cached.get("text") or ""))
            return cached_text or text, "pdf_ocr_cached"
        return text, cached_status or "pdf_ocr_cached_skip"

    size_mb = path.stat().st_size / (1024 * 1024)
    if page_count > PDF_OCR_MAX_PAGES or size_mb > PDF_OCR_MAX_MB:
        reason_parts = []
        if page_count > PDF_OCR_MAX_PAGES:
            reason_parts.append(f"pages>{PDF_OCR_MAX_PAGES}")
        if size_mb > PDF_OCR_MAX_MB:
            reason_parts.append(f"size_mb>{PDF_OCR_MAX_MB}")
        update_pdf_ocr_cache(
            path,
            status="pdf_ocr_skipped_limit",
            page_count=page_count,
            reason=";".join(reason_parts),
        )
        return text, "pdf_ocr_skipped_limit"

    ocr_text, ocr_status = extract_pdf_text_with_ocr(path, page_count=page_count)
    return normalize_text(ocr_text or text), ocr_status


def extract_pdf_text_with_ocr(path: Path, *, page_count: int) -> tuple[str, str]:
    PDF_OCR_TEMP_ROOT.mkdir(parents=True, exist_ok=True)
    try:
        with tempfile.TemporaryDirectory(
            prefix="wiki_ocr_", dir=str(PDF_OCR_TEMP_ROOT)
        ) as tmpdir:
            tmp = Path(tmpdir)
            output_pdf = tmp / "ocr_output.pdf"
            sidecar = tmp / "ocr_sidecar.txt"
            command = [
                "ocrmypdf",
                "-j",
                "1",
                "--force-ocr",
                "--skip-big",
                "80",
                "--output-type",
                "pdf",
                "--sidecar",
                str(sidecar),
                "-l",
                "chi_sim+eng",
                "--tesseract-timeout",
                "180",
                str(path),
                str(output_pdf),
            ]
            completed = subprocess.run(
                command,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="ignore",
                timeout=PDF_OCR_TIMEOUT,
            )
            if completed.returncode != 0 or not sidecar.exists():
                update_pdf_ocr_cache(
                    path,
                    status="pdf_ocr_failed",
                    page_count=page_count,
                    reason=f"returncode={completed.returncode}",
                )
                return "", "pdf_ocr_failed"
            ocr_text = normalize_text(
                sidecar.read_text(encoding="utf-8", errors="ignore")
            )
            if not ocr_text:
                update_pdf_ocr_cache(
                    path,
                    status="pdf_ocr_failed",
                    page_count=page_count,
                    reason="empty_sidecar",
                )
                return "", "pdf_ocr_failed"
            update_pdf_ocr_cache(
                path, status="success", text=ocr_text, page_count=page_count
            )
            return ocr_text, "pdf_ocr"
    except subprocess.TimeoutExpired:
        update_pdf_ocr_cache(
            path,
            status="pdf_ocr_timeout",
            page_count=page_count,
            reason=f"timeout={PDF_OCR_TIMEOUT}",
        )
        return "", "pdf_ocr_timeout"
    except Exception as exc:
        update_pdf_ocr_cache(
            path,
            status="pdf_ocr_failed",
            page_count=page_count,
            reason=str(exc)[:200],
        )
        return "", "pdf_ocr_failed"


def extract_pptx_text(path: Path) -> str:
    prs = Presentation(str(path))
    slides = []
    for index, slide in enumerate(prs.slides, start=1):
        lines = [f"第 {index} 页"]
        for shape in slide.shapes:
            if hasattr(shape, "text"):
                text = str(shape.text).strip()
                if text:
                    lines.append(text)
        slides.append("\n".join(lines))
    return normalize_text("\n\n".join(slides))


def extract_rtf_text(path: Path) -> str:
    raw = path.read_text(encoding="utf-8", errors="ignore")
    raw = re.sub(r"\\'[0-9a-fA-F]{2}", " ", raw)
    raw = re.sub(r"\\[a-zA-Z]+\d* ?", " ", raw)
    raw = raw.replace("{", " ").replace("}", " ")
    return normalize_text(raw)


def extract_doc_text(path: Path) -> str:
    data = path.read_bytes()
    decoded_candidates = []
    for encoding in ("utf-8", "gb18030", "utf-16le", "latin1"):
        try:
            decoded_candidates.append(data.decode(encoding, errors="ignore"))
        except Exception:
            continue
    for decoded in decoded_candidates:
        matches = re.findall(
            r"[\u4e00-\u9fffA-Za-z0-9][\u4e00-\u9fffA-Za-z0-9（）()【】《》、，。；：:,. \-_/]{8,}",
            decoded,
        )
        text = normalize_text("\n".join(matches))
        if len(text) >= 120:
            return text
    return ""


def extract_zip_text(path: Path) -> str:
    with zipfile.ZipFile(path, "r") as zf:
        names = sorted(zf.namelist())
    if not names:
        return ""
    return normalize_text("压缩包内文件：\n" + "\n".join(names))


def extract_plain_text(path: Path) -> str:
    return normalize_text(path.read_text(encoding="utf-8"))


def extract_text(path: Path) -> tuple[str, str]:
    suffix = path.suffix.lower()
    try:
        if suffix in {".md", ".markdown", ".txt"}:
            return extract_plain_text(path), "full"
        if suffix == ".docx":
            return extract_docx_text(path), "full"
        if suffix == ".pdf":
            return extract_pdf_text(path)
        if suffix == ".pptx":
            return extract_pptx_text(path), "full"
        if suffix == ".rtf":
            return extract_rtf_text(path), "fallback"
        if suffix == ".doc":
            text = extract_doc_text(path)
            return (text, "fallback" if text else "unsupported")
        if suffix == ".zip":
            return extract_zip_text(path), "listing"
    except Exception as exc:
        return f"正文提取失败：{exc}", "error"
    return "", "unsupported"


def preview_text(text: str, limit: int = 1200) -> str:
    return normalize_text(text)[:limit]


def guess_layer(rel_path: Path) -> str:
    top = rel_path.parts[0] if len(rel_path.parts) > 1 else "__root__"
    joined = str(rel_path).lower()
    name = rel_path.name.lower()

    if top == "高新&研发":
        if "2025、2026赢科合规指引文件".lower() in joined:
            return "04"
        return "01"
    if top in {
        "赢科日常咨询问题",
        "赢科人工成本数据",
        "赢科2025年研发合同",
        "关于2026年研发活动立项方案评估",
    }:
        return "02"
    if top in {"赢科高新复审【全部资料】", "盈科高新技术复审_专项报告"}:
        return "03"
    if top == "【自用】研发费用加计扣除审核底稿":
        return "04"

    # Shared knowledge articles can arrive under daily append without an obvious
    # parent directory, so keep title-based routing a bit smarter here.
    if "高新技术企业认定" in name and ("对比解析" in name or "解析" in name):
        return "01"
    if "研发费用" in name and "全口径解析" in name:
        return "01"
    if any(
        key in name
        for key in ["执行标准", "管理制度", "备查资料", "留存备查", "表单", "落地要点"]
    ):
        return "04"

    if any(
        key in name
        for key in ["复审", "专项审计报告", "财务情况说明书", "抽凭", "发票及附件"]
    ):
        return "03"
    if any(
        key in name
        for key in ["整改", "合规", "证据链", "操作规范", "管控", "管理建议"]
    ):
        return "04"
    if any(
        key in name
        for key in ["办法", "指引", "政策", "国家重点支持", "案例", "申报", "核查"]
    ):
        return "01"
    return "02"


def company_match_text(project_name: str, rel_path: Path) -> str:
    parts = [project_name, str(rel_path), rel_path.name, rel_path.stem, *rel_path.parts]
    return " ".join(parts)


def match_company(project_name: str, rel_path: Path) -> dict[str, object]:
    text = company_match_text(project_name, rel_path)
    configs = get_company_configs()
    candidates: list[str] = []

    for company in real_company_names():
        meta = configs[company]
        project_folder = str(meta.get("project_folder") or "").strip()
        folder_name = str(meta["folder_name"])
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
        meta = configs[company]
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
        if daily_subdir in SHARED_SUBDIR_KEYWORDS:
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
        if any(keyword in daily_subdir for keyword in SHARED_SUBDIR_KEYWORDS):
            return {
                "source_zone": source_zone,
                "material_scope": "shared",
                "scope_match_type": "subdirectory",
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


def is_high_value(rel_path: Path) -> bool:
    joined = str(rel_path)
    return any(keyword in joined for keyword in HIGH_VALUE_KEYWORDS)


def assign_topics(rel_path: Path, layer: str) -> list[str]:
    joined = str(rel_path)
    topics: list[str] = []

    if layer == "01":
        if "高新技术企业认定" in joined and ("对比解析" in joined or "解析" in joined):
            topics.append("专题-高新技术企业认定法规")
        elif any(key in joined for key in ["高新", "高企", "国家重点支持"]):
            topics.append("专题-高新技术企业认定法规")
        if any(
            key in joined
            for key in ["案例", "申报", "核查", "技巧", "风险指标", "流程"]
        ):
            topics.append("专题-典型案例与核查要点")
        if not topics or (
            "高新技术企业认定" not in joined
            and any(
                key in joined
                for key in ["研发费用", "加计扣除", "辅助帐", "归集", "全口径解析"]
            )
        ):
            topics.append("专题-研发费用加计扣除法规")
    elif layer == "02":
        if any(
            key in joined
            for key in [
                "借调",
                "人工成本",
                "外聘",
                "工资",
                "薪酬",
                "个税",
                "社保",
                "公积金",
            ]
        ):
            topics.append("专题-借调与外聘研发人员")
        if any(key in joined for key in ["委外", "备案", "合同", "开发合同", "验收"]):
            topics.append("专题-委外研发与合同备案")
        if any(
            key in joined
            for key in ["创新", "概况", "答复", "回复", "0-1", "先进性", "项目"]
        ):
            topics.append("专题-创新性说明与项目答复")
        if not topics:
            topics.append("专题-企业研发费用加计扣除常见问题")
    elif layer == "03":
        topics.append("专题-高新复审总体资料地图")
        if any(
            key in joined
            for key in ["专项", "审计报告", "财务情况说明书", "收入", "费用"]
        ):
            topics.append("专题-专项报告与财务说明")
        if any(key in joined for key in ["抽凭", "会计凭证", "发票", "附件"]):
            topics.append("专题-抽凭与发票附件")
    elif layer == "04":
        if any(
            key in joined for key in ["整改", "框架报告", "管理建议", "合规", "管控"]
        ):
            topics.append("专题-企业合规整改框架")
        if any(
            key in joined
            for key in ["证据链", "资料", "问卷", "清单", "留存备查", "备查资料"]
        ):
            topics.append("专题-研发证据链与资料清单")
        if any(
            key in joined
            for key in [
                "操作规范",
                "预算",
                "制度",
                "指引",
                "执行标准",
                "表单",
                "落地要点",
            ]
        ):
            topics.append("专题-制度与操作规范")
        if not topics:
            topics.append("专题-企业合规整改框架")

    seen = set()
    result = []
    for topic in topics:
        if topic not in seen:
            seen.add(topic)
            result.append(topic)
    return result


def evidence_note_name(rel_path: Path, layer: str) -> str | None:
    joined = str(rel_path)
    year = detect_year(joined) or "汇总"
    layer_label = LAYER_ORDER[layer]
    if any(key in joined for key in ["抽凭", "会计凭证"]):
        return f"证据-{layer_label}-研发费用抽凭-{year}"
    if any(key in joined for key in ["发票", "附件"]):
        return f"证据-{layer_label}-研发费用发票附件-{year}"
    if layer == "02" and any(key in joined for key in ["截图"]):
        return "证据-企业研发费用加计扣除问题-项目截图与辅助材料"
    return None


def resolved_evidence_note_name(base_name: str, info: dict[str, object]) -> str:
    material_scope = str(info["material_scope"])
    project_root = str(info["project_root"])
    company = str(info.get("company") or "")
    if material_scope == "shared":
        return f"{base_name}-共享-{project_root}"
    if material_scope == "company" and company:
        return f"{base_name}-{project_root}"
    return f"{base_name}-待识别-{project_root}"


def source_note_path(rel_path: Path, layer: str) -> Path:
    return SOURCE_LAYER_DIRS[layer] / f"来源-{slugify_name(rel_path.stem)}.md"


def content_note_path(rel_path: Path, layer: str, unique_key: str) -> Path:
    base = slugify_name(rel_path.stem)
    suffix = short_hash(unique_key)
    return CONTENT_LAYER_DIRS[layer] / f"内容-{base}-{suffix}.md"


def topic_path(topic_name: str) -> Path:
    layer = TOPIC_DEFS[topic_name]["layer"]
    return LAYER_PATHS[layer] / f"{topic_name}.md"


def scan_files() -> list[dict[str, object]]:
    results: list[dict[str, object]] = []
    used_source_stems: set[str] = set()

    for project_root in discover_project_roots():
        project_name = project_root_name(project_root)
        for path in sorted(project_root.rglob("*")):
            if not path.is_file():
                continue
            rel = path.relative_to(project_root)
            if should_skip_file(rel):
                continue

            stat = path.stat()
            layer = guess_layer(rel)
            material_result = resolve_material_context(project_name, rel)
            company = str(material_result["company"])
            unique_key = f"{project_name}/{rel.as_posix()}"
            topics = assign_topics(rel, layer)
            high_value = is_high_value(rel)
            evidence_name = None if high_value else evidence_note_name(rel, layer)
            if evidence_name:
                evidence_name = resolved_evidence_note_name(
                    evidence_name,
                    {
                        "material_scope": material_result["material_scope"],
                        "project_root": project_name,
                        "company": company,
                    },
                )

            src_path = None
            if high_value:
                src_path = source_note_path(rel, layer)
                if src_path.stem in used_source_stems:
                    src_path = (
                        SOURCE_LAYER_DIRS[layer]
                        / f"来源-{slugify_name(rel.stem)}-{short_hash(unique_key)}.md"
                    )
                used_source_stems.add(src_path.stem)

            content_path = content_note_path(rel, layer, unique_key)
            top_label = rel.parts[0] if rel.parts else "根目录文件"
            directory_note = (
                DIRECTORY_INDEX_DIR
                / f"目录索引-{slugify_name(project_name)}-{slugify_name(top_label)}.md"
            )
            vault_file_path = path if str(path).startswith(str(VAULT_ROOT)) else None

            results.append(
                {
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
                    "creation_time": datetime.fromtimestamp(stat.st_ctime),
                    "last_write_time": datetime.fromtimestamp(stat.st_mtime),
                }
            )
    return results


def create_content_notes(
    files: list[dict[str, object]],
) -> dict[str, list[dict[str, object]]]:
    content_by_topic: dict[str, list[dict[str, object]]] = defaultdict(list)

    for info in files:
        rel: Path = info["rel"]  # type: ignore[assignment]
        layer: str = info["layer"]  # type: ignore[assignment]
        topics: list[str] = info["topics"]  # type: ignore[assignment]
        content_path: Path = info["content_note_path"]  # type: ignore[assignment]
        content_name = content_path.stem

        extracted_text, extract_status = extract_text(info["path"])  # type: ignore[arg-type]
        excerpt = preview_text(extracted_text)
        info["extract_status"] = extract_status
        info["content_excerpt"] = excerpt

        topic_links = "\n".join(f"- 所属专题：[[{topic}]]" for topic in topics)
        source_note_name = info["source_note_path"].stem if info["source_note_path"] else None  # type: ignore[union-attr]
        evidence_note_name = info["evidence_name"]
        vault_path: Path | None = info["vault_file_path"]  # type: ignore[assignment]
        effective_source_path = vault_path if vault_path else Path(info["path"])

        if vault_path and vault_path.exists():
            raw_link = relative_md_link(content_path, vault_path, "打开仓内原文件")
            raw_embed = (
                relative_obsidian_embed(content_path, vault_path)
                if info["extension"] == ".pdf"
                else ""
            )
        else:
            raw_link = f"[打开原项目文件](file:///{str(effective_source_path).replace(os.sep, '/')})"
            raw_embed = ""

        frontmatter = build_frontmatter(
            {
                **note_frontmatter_fields(info, content_name, "content", topics),
                "aliases": [slugify_name(rel.stem)],
            }
        )

        if info["extension"] == ".pdf" and raw_embed and not extracted_text:
            excerpt = "当前未抽取出稳定文本，已在下方直接内嵌原 PDF 供查看。"
            content_block = "请直接查看下方“原文件预览”中的 PDF 原文。"
        elif extract_status in {"unsupported", "error"} and not extracted_text:
            content_block = (
                "当前文件类型无法稳定提取全文。请通过上方原文件链接查看原始内容。"
            )
        else:
            content_block = (
                extracted_text if extracted_text else "当前未提取到可用正文。"
            )

        source_block = (
            f"- 来源：[[{source_note_name}]]"
            if source_note_name
            else "- 本文件当前无单独来源页，已直接挂接专题。"
        )
        evidence_block = (
            f"- 证据：[[{evidence_note_name}]]"
            if evidence_note_name
            else "- 本文件未进入批次证据页。"
        )

        content = f"""
{frontmatter}

# {content_name}

> [!abstract]
> 本页用于承载源文件 `{rel.name}` 的 Markdown 内容，便于在 Obsidian / LLM 查询过程中直接查看正文。

## 一、文件入口

- 原始文件路径：`{effective_source_path}`
- 所属项目目录：`{info['project_root']}`
- 来源分区：`{info['source_zone']}`
- 文件类型：`{info['extension']}`
- 打开原文件：{raw_link}
- 上级：[[{MOC_PATHS[layer].stem}]]
{company_scope_entry(info)}

## 二、关联导航

{source_block}
{evidence_block}
- 上级：[[MOC-总索引]]
{company_scope_backlink(info)}
{topic_links}

## 三、内容摘要

{excerpt if excerpt else "当前未提取到有效摘要。"}

## 四、正文内容

{content_block}

## 五、原文件预览

{raw_embed if raw_embed else "当前文件类型不支持页内预览，请使用上方原文件链接打开。"}
"""
        write_text(content_path, content)
        info["note_targets"] = [content_name, *topics]
        company_link = company_moc_link(info)
        if company_link:
            info["note_targets"].append(company_link)
        if source_note_name:
            info["note_targets"].append(source_note_name)
        if evidence_note_name:
            info["note_targets"].append(evidence_note_name)
        for topic in topics:
            content_by_topic[topic].append(info)

    return content_by_topic


def create_source_notes(
    files: list[dict[str, object]],
) -> dict[str, list[dict[str, object]]]:
    source_by_topic: dict[str, list[dict[str, object]]] = defaultdict(list)

    for info in files:
        if not info["high_value"]:
            continue
        rel: Path = info["rel"]  # type: ignore[assignment]
        layer: str = info["layer"]  # type: ignore[assignment]
        topics: list[str] = info["topics"]  # type: ignore[assignment]
        note_path: Path = info["source_note_path"]  # type: ignore[assignment]
        note_name = note_path.stem
        content_name = info["content_note_name"]
        excerpt = info.get("content_excerpt") or "当前未提取到可稳定复用的正文摘录。"
        effective_source_path = (
            Path(info["vault_file_path"])
            if info.get("vault_file_path")
            else Path(info["path"])
        )

        frontmatter = build_frontmatter(
            {
                **note_frontmatter_fields(info, note_name, "source", topics),
                "aliases": [slugify_name(rel.stem)],
            }
        )
        topic_links = "\n".join(f"- 所属专题：[[{topic}]]" for topic in topics)
        content = f"""
{frontmatter}

# {note_name}

> [!abstract]
> 本页是源文件 `{rel.name}` 的来源说明页，用于承接分类、价值判断和跳转入口。

## 一、来源信息

- 原始文件：`{effective_source_path}`
- 所属项目目录：`{info['project_root']}`
- 来源分区：`{info['source_zone']}`
- 文件类型：`{info['extension']}`
- 文件大小：`{info['size']}` 字节
- 创建时间：`{info['creation_time'].strftime('%Y-%m-%d %H:%M:%S')}`
- 最后修改：`{info['last_write_time'].strftime('%Y-%m-%d %H:%M:%S')}`

## 二、归类结果

- 上级：[[{MOC_PATHS[layer].stem}]]
{company_scope_entry(info)}
{topic_links}

## 三、内容入口

- 内容：[[{content_name}]]

## 四、文本摘录

{excerpt}

## 五、关联导航

- 上级：[[MOC-总索引]]
"""
        write_text(note_path, content)
        info["source_note_name"] = note_name
        if note_name not in info["note_targets"]:
            info["note_targets"].append(note_name)
        for topic in topics:
            source_by_topic[topic].append(info)

    return source_by_topic


def build_evidence_groups(
    files: list[dict[str, object]],
) -> dict[tuple[str, str], list[dict[str, object]]]:
    groups: dict[tuple[str, str], list[dict[str, object]]] = defaultdict(list)
    for info in files:
        if info["high_value"]:
            continue
        if info["evidence_name"]:
            groups[(info["layer"], info["evidence_name"])].append(info)
    return groups


def create_evidence_notes(
    groups: dict[tuple[str, str], list[dict[str, object]]],
) -> dict[str, list[str]]:
    evidence_by_topic: dict[str, list[str]] = defaultdict(list)

    for (layer, evidence_name), items in groups.items():
        path = LAYER_PATHS[layer] / f"{evidence_name}.md"
        topic_names = sorted({topic for item in items for topic in item["topics"]})
        topic_links = "\n".join(
            f"- 所属专题：[[{topic}]]" for topic in topic_names
        )

        lines = []
        for item in sorted(items, key=lambda x: str(x["rel"])):
            rel = item["rel"]
            content_name = item["content_note_name"]
            lines.append(f"- 下级：[[{content_name}]] | `{rel}`")

        frontmatter = build_frontmatter(
            note_frontmatter_fields(items[0], evidence_name, "evidence", topic_names)
        )

        content = f"""
{frontmatter}

# {evidence_name}

> [!abstract]
> 本页汇总同一批次的原始材料。每条记录都回链到对应内容页，避免逐文件来源页泛滥。

## 一、归类结果

- 上级：[[{MOC_PATHS[layer].stem}]]
{company_scope_entry(items[0])}
{topic_links}

## 二、覆盖文件

{chr(10).join(lines)}

## 三、关联导航

- 上级：[[MOC-总索引]]
"""
        write_text(path, content)
        for topic in topic_names:
            evidence_by_topic[topic].append(evidence_name)

    return evidence_by_topic


def create_topic_notes(
    files: list[dict[str, object]],
    source_by_topic: dict[str, list[dict[str, object]]],
    content_by_topic: dict[str, list[dict[str, object]]],
    evidence_by_topic: dict[str, list[str]],
) -> None:
    for topic_name, meta in TOPIC_DEFS.items():
        layer = meta["layer"]
        path = topic_path(topic_name)
        related_files = [item for item in files if topic_name in item["topics"]]
        source_notes = sorted(
            {
                item.get("source_note_name")
                for item in source_by_topic.get(topic_name, [])
                if item.get("source_note_name")
            }
        )
        content_notes = sorted(
            {item["content_note_name"] for item in content_by_topic.get(topic_name, [])}
        )
        evidence_notes = sorted(set(evidence_by_topic.get(topic_name, [])))
        directory_notes = sorted(
            {item["directory_note"].stem for item in related_files}
        )

        frontmatter = build_frontmatter(
            {
                "title": topic_name,
                "tags": ["topic", LAYER_ORDER[layer]],
                "type": "topic",
                "layer": LAYER_ORDER[layer],
                "status": "active",
            }
        )
        source_block = (
            "\n".join(f"- 来源：[[{name}]]" for name in source_notes)
            if source_notes
            else "- 暂无独立来源笔记"
        )
        content_block = (
            "\n".join(f"- 下级：[[{name}]]" for name in content_notes)
            if content_notes
            else "- 暂无内容页"
        )
        evidence_block = (
            "\n".join(f"- 证据：[[{name}]]" for name in evidence_notes)
            if evidence_notes
            else "- 暂无批次证据笔记"
        )
        directory_block = (
            "\n".join(f"- 下级：[[{name}]]" for name in directory_notes)
            if directory_notes
            else "- 暂无目录索引"
        )

        content = f"""
{frontmatter}

# {topic_name}

> [!abstract]
> {meta['desc']}

## 一、主题位置

- 上级：[[{MOC_PATHS[layer].stem}]]
- 上级：[[MOC-总索引]]

## 二、关联来源笔记

{source_block}

## 三、关联内容页

{content_block}

## 四、关联证据笔记

{evidence_block}

## 五、目录索引入口

{directory_block}

## 六、覆盖情况

- 当前关联原始文件数：`{len(related_files)}`
"""
        write_text(path, content)


def create_moc_notes(files: list[dict[str, object]]) -> None:
    for layer, moc_path in MOC_PATHS.items():
        topics = [name for name, meta in TOPIC_DEFS.items() if meta["layer"] == layer]
        file_count = sum(1 for item in files if item["layer"] == layer)
        source_count = sum(
            1 for item in files if item["layer"] == layer and item["high_value"]
        )
        evidence_count = len(
            {
                item["evidence_name"]
                for item in files
                if item["layer"] == layer and item["evidence_name"]
            }
        )
        content_count = sum(1 for item in files if item["layer"] == layer)
        topic_lines = "\n".join(f"- 下级：[[{topic}]]" for topic in topics)

        frontmatter = build_frontmatter(
            {
                "title": moc_path.stem,
                "tags": ["moc", LAYER_ORDER[layer]],
                "type": "moc",
                "layer": LAYER_ORDER[layer],
                "status": "active",
            }
        )
        content = f"""
{frontmatter}

# {moc_path.stem}

> [!abstract]
> 本页是“{LAYER_ORDER[layer]}”层的导航页，用于聚合专题、来源笔记、内容页和证据批次。

## 一、层级概览

- 覆盖原始文件数：`{file_count}`
- 高价值来源笔记数：`{source_count}`
- 内容页数：`{content_count}`
- 批次证据笔记数：`{evidence_count}`

## 二、专题入口

{topic_lines}

## 三、返回导航

- 上级：[[MOC-总索引]]
"""
        write_text(moc_path, content)


def select_company_note_links(
    items: list[dict[str, object]], *, limit: int = 40, source_only: bool = False
) -> list[str]:
    links: list[str] = []
    seen: set[str] = set()
    for info in items:
        candidates = []
        if source_only and info.get("source_note_name"):
            candidates.append(info["source_note_name"])
        elif not source_only:
            if info.get("source_note_name"):
                candidates.append(info["source_note_name"])
            candidates.append(info["content_note_name"])
            if info.get("evidence_name"):
                candidates.append(info["evidence_name"])
        for candidate in candidates:
            if candidate and candidate not in seen:
                seen.add(candidate)
                links.append(candidate)
            if len(links) >= limit:
                return links
    return links


def create_company_pages(
    files: list[dict[str, object]],
    evidence_groups: dict[tuple[str, str], list[dict[str, object]]],
) -> None:
    company_materials = [
        item
        for item in files
        if item["material_scope"] == "company" and item["company"]
    ]
    unresolved_materials = [
        item for item in files if item["material_scope"] == "unresolved"
    ]
    active_companies = sorted({str(item["company"]) for item in company_materials})
    company_links = [
        f"- 下级：[[{company_moc_name(company)}]]" for company in active_companies
    ]
    company_block = (
        chr(10).join(company_links)
        if company_links
        else "- 当前还没有形成已识别企业材料"
    )
    unresolved_count = len(unresolved_materials)
    unresolved_link = (
        f"- 下级：[[{company_moc_name(UNRESOLVED_COMPANY_NAME)}]]"
        if unresolved_count
        else "- 当前没有待识别企业材料"
    )
    index_frontmatter = build_frontmatter(
        {
            "title": "MOC-企业索引",
            "tags": ["moc", "company"],
            "type": "moc",
            "status": "active",
        }
    )
    index_content = f"""
{index_frontmatter}

# MOC-企业索引

> [!abstract]
> 本页用于管理企业维度的知识入口。基础税法、法规、案例继续沉淀在通用知识层，企业专区负责承载企业背景、数据、风险和顾问输出。

## 一、企业入口

{company_block}

## 二、待识别企业

{unresolved_link}

## 三、返回导航

- 上级：[[MOC-总索引]]
"""
    write_text(COMPANY_INDEX_PATH, index_content)

    if unresolved_count:
        unresolved_frontmatter = build_frontmatter(
            {
                "title": company_moc_name(UNRESOLVED_COMPANY_NAME),
                "tags": ["moc", "company", UNRESOLVED_COMPANY_NAME],
                "type": "moc",
                "company": UNRESOLVED_COMPANY_NAME,
                "status": "active",
            }
        )
        unresolved_links = "\n".join(
            f"- 下级：[[{name}]]"
            for name in select_company_note_links(
                [item for item in files if item["material_scope"] == "unresolved"],
                limit=80,
            )
        )
        unresolved_content = f"""
{unresolved_frontmatter}

# {company_moc_name(UNRESOLVED_COMPANY_NAME)}

> [!abstract]
> 本页承接暂时无法识别归属企业的材料。此类材料不会默认归到任意已识别企业。

## 一、待处理概览

- 当前待识别文件数：`{unresolved_count}`

## 二、待处理材料

{unresolved_links if unresolved_links else "- 暂无待识别材料"}

## 三、返回导航

- 返回企业索引：[[MOC-企业索引]]
- 上级：[[MOC-总索引]]
"""
        write_text(company_moc_path(UNRESOLVED_COMPANY_NAME), unresolved_content)

    for company in active_companies:
        company_files = [
            item for item in company_materials if item["company"] == company
        ]
        if not company_files:
            continue

        profile_items = [
            item
            for item in company_files
            if any(
                key in str(item["rel"])
                for key in [
                    "概况",
                    "简介",
                    "背景",
                    "主体",
                    "公司",
                    "介绍",
                    "情况说明",
                    "项目概况",
                    "立项方案",
                ]
            )
        ]
        data_items = [
            item
            for item in company_files
            if any(
                key in str(item["rel"])
                for key in [
                    "数据",
                    "清单",
                    "说明书",
                    "专项",
                    "收入",
                    "费用",
                    "人工成本",
                    "合同",
                    "台账",
                    "财务",
                ]
            )
            or item["layer"] == "03"
        ]
        risk_items = [
            item
            for item in company_files
            if item["layer"] in {"02", "03"}
            or any(
                key in str(item["rel"])
                for key in ["问题", "风险", "差异", "不匹配", "诊断", "核查", "答复"]
            )
        ]
        plan_items = [
            item
            for item in company_files
            if item["layer"] == "04"
            or any(
                key in str(item["rel"])
                for key in [
                    "整改",
                    "合规",
                    "方案",
                    "建议",
                    "证据链",
                    "规范",
                    "框架报告",
                ]
            )
        ]

        if not profile_items:
            profile_items = company_files[:20]
        if not data_items:
            data_items = company_files[:40]

        evidence_names = sorted(
            {
                evidence_name
                for (_, evidence_name), items in evidence_groups.items()
                if items
                and items[0]["material_scope"] == "company"
                and items[0]["company"] == company
            }
        )
        risk_topics = [
            "专题-企业研发费用加计扣除常见问题",
            "专题-借调与外聘研发人员",
            "专题-委外研发与合同备案",
            "专题-创新性说明与项目答复",
            "专题-高新复审总体资料地图",
            "专题-专项报告与财务说明",
            "专题-抽凭与发票附件",
        ]
        plan_topics = [
            "专题-企业合规整改框架",
            "专题-研发证据链与资料清单",
            "专题-制度与操作规范",
        ]

        moc_frontmatter = build_frontmatter(
            {
                "title": company_moc_name(company),
                "tags": ["moc", "company", company],
                "type": "moc",
                "company": company,
                "status": "active",
            }
        )
        moc_content = f"""
{moc_frontmatter}

# {company_moc_name(company)}

> [!abstract]
> 本页是企业 `{company}` 的工作入口。你可以从这里先看企业背景和资料，再回到通用法规、案例和专题去做针对性判断。

## 一、企业概览

- 企业名称：`{company}`
- 当前纳入原始文件数：`{len(company_files)}`
- 高价值来源笔记数：`{sum(1 for item in company_files if item['high_value'])}`
- 内容页数：`{len(company_files)}`
- 批次证据笔记数：`{len(evidence_names)}`

## 二、企业工作入口

- 下级：[[{company_page_name(company, 'profile')}]]
- 下级：[[{company_page_name(company, 'data')}]]
- 下级：[[{company_page_name(company, 'risk')}]]
- 下级：[[{company_page_name(company, 'plan')}]]

## 三、基础知识入口

- 下级：[[MOC-法规政策与案例]]
- 下级：[[MOC-企业研发费用加计扣除问题]]
- 下级：[[MOC-高新复审]]
- 下级：[[MOC-合规指导]]

## 四、返回导航

- 上级：[[MOC-企业索引]]
- 上级：[[MOC-总索引]]
"""
        write_text(company_moc_path(company), moc_content)

        page_defs = [
            (
                "profile",
                "企业业务背景、主体信息和项目概况入口。",
                profile_items,
                ["专题-创新性说明与项目答复", "专题-专项报告与财务说明"],
            ),
            (
                "data",
                "企业资料、数据、专项报告、合同和财务资料地图。",
                data_items,
                [
                    "专题-专项报告与财务说明",
                    "专题-抽凭与发票附件",
                    "专题-委外研发与合同备案",
                ],
            ),
            (
                "risk",
                "企业当前税务问题、复审风险和顾问关注点。",
                risk_items,
                risk_topics,
            ),
            (
                "plan",
                "企业整改方案、合规建议和顾问输出入口。",
                plan_items,
                plan_topics,
            ),
        ]

        for page_type, desc, items, topics in page_defs:
            note_links = select_company_note_links(items)
            note_block = (
                "\n".join(f"- 下级：[[{name}]]" for name in note_links)
                if note_links
                else "- 暂无匹配页面"
            )
            topic_block = "\n".join(f"- 下级：[[{name}]]" for name in topics)
            page_frontmatter = build_frontmatter(
                {
                    "title": company_page_name(company, page_type),
                    "tags": ["company", company, page_type],
                    "type": "company-view",
                    "company": company,
                    "status": "active",
                }
            )
            page_content = f"""
{page_frontmatter}

# {company_page_name(company, page_type)}

> [!abstract]
> {desc}

## 一、企业入口

- 上级：[[{company_moc_name(company)}]]
- 上级：[[MOC-企业索引]]
- 上级：[[MOC-总索引]]

## 二、关联基础知识

{topic_block}

## 三、关联企业材料

{note_block}
"""
            write_text(company_page_path(company, page_type), page_content)


def create_directory_indexes(files: list[dict[str, object]]) -> None:
    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for info in files:
        grouped[info["directory_note"].stem].append(info)

    for note_name, items in grouped.items():
        lines = []
        for info in sorted(items, key=lambda x: str(x["rel"])):
            rel = info["rel"]
            layer_name = LAYER_ORDER[info["layer"]]
            scope_name = scope_label(info)
            content_target = f"[[{info['content_note_name']}]]"
            source_target = (
                f"[[{info['source_note_name']}]]"
                if info.get("source_note_name")
                else "无独立来源页"
            )
            evidence_target = (
                f"[[{info['evidence_name']}]]" if info["evidence_name"] else "无证据页"
            )
            topic_text = "、".join(f"[[{topic}]]" for topic in info["topics"])
            lines.append(
                f"- 下级：{content_target} | 来源：{source_target} | 证据：{evidence_target} | `[{info['project_root']}] {rel}` | {scope_name} | {layer_name} | 所属专题：{topic_text}"
            )

        frontmatter = build_frontmatter(
            {
                "title": note_name,
                "tags": ["directory-index"],
                "type": "index",
                "status": "active",
            }
        )
        content = f"""
{frontmatter}

# {note_name}

> [!abstract]
> 本页按原始目录汇总全部已纳入 LLM Wiki 的源文件，并为每个文件提供内容页入口。

## 一、文件列表

{chr(10).join(lines)}

## 二、返回导航

- 上级：[[MOC-总索引]]
"""
        write_text(DIRECTORY_INDEX_DIR / f"{note_name}.md", content)


def create_total_indexes(files: list[dict[str, object]]) -> None:
    overall = len(files)
    high_value = sum(1 for item in files if item["high_value"])
    evidence = len({item["evidence_name"] for item in files if item["evidence_name"]})
    content_count = len(files)
    directory_notes = sorted({item["directory_note"].stem for item in files})
    shared_count = sum(1 for item in files if item["material_scope"] == "shared")
    company_count = sum(1 for item in files if item["material_scope"] == "company")
    unresolved_count = sum(
        1 for item in files if item["material_scope"] == "unresolved"
    )
    active_companies = sorted(
        {
            str(item["company"])
            for item in files
            if item["material_scope"] == "company" and item["company"]
        }
    )
    company_lines = "\n".join(
        f"- 下级：[[{company_moc_name(company)}]]" for company in active_companies
    )
    if not company_lines:
        company_lines = "- 当前没有已识别企业材料"
    unresolved_line = (
        f"- 下级：[[{company_moc_name(UNRESOLVED_COMPANY_NAME)}]]"
        if unresolved_count
        else "- 当前没有待识别企业材料"
    )

    frontmatter = build_frontmatter(
        {
            "title": "MOC-总索引",
            "tags": ["moc", "index"],
            "type": "moc",
            "status": "active",
        }
    )
    moc_lines = "\n".join(f"- 下级：[[{path.stem}]]" for path in MOC_PATHS.values())
    directory_lines = "\n".join(f"- 下级：[[{name}]]" for name in directory_notes)
    content = f"""
{frontmatter}

# MOC-总索引

> [!abstract]
> 本页是 `高新、研发费用加计扣除仓` 的主入口，当前已扩展到可直接阅读源文件内容的内容页结构。

## 一、总览

- 扫描原始文件数：`{overall}`
- 高价值来源笔记数：`{high_value}`
- 内容页数：`{content_count}`
- 批次证据笔记数：`{evidence}`
- 共享知识层材料数：`{shared_count}`
- 企业材料数：`{company_count}`
- 待识别材料数：`{unresolved_count}`
- 现有 handoff：[[2026年7月31日handoff赢科研发费用计价扣除]]

## 二、层级入口

{moc_lines}

## 三、企业入口

- 下级：[[MOC-企业索引]]
{company_lines}
{unresolved_line}

## 四、目录索引

{directory_lines}
"""
    write_text(TOTAL_INDEX_DIR / "MOC-总索引.md", content)

    compatibility_frontmatter = build_frontmatter(
        {
            "title": "MOC总索引",
            "aliases": ["旧版MOC总索引"],
            "tags": ["moc", "index", "compatibility"],
            "type": "moc",
            "status": "active",
        }
    )
    compatibility = f"""
{compatibility_frontmatter}

# MOC总索引

> [!note]
> 本页保留为兼容入口。新的主导航页见：[[MOC-总索引]]

## 入口

- 新版总索引：[[MOC-总索引]]
- 历史 handoff：[[2026年7月31日handoff赢科研发费用计价扣除]]
- 企业索引：[[MOC-企业索引]]
- 法规政策与案例：[[MOC-法规政策与案例]]
- 企业研发费用加计扣除问题：[[MOC-企业研发费用加计扣除问题]]
- 高新复审：[[MOC-高新复审]]
- 合规指导：[[MOC-合规指导]]
"""
    write_text(VAULT_ROOT / "MOC总索引.md", compatibility)


def create_bridge_notes() -> None:
    for term, topics in BRIDGE_TOPICS.items():
        frontmatter = build_frontmatter(
            {
                "title": term,
                "tags": ["bridge", "glossary"],
                "type": "bridge",
                "status": "active",
            }
        )
        links = "\n".join(f"- 所属专题：[[{topic}]]" for topic in topics)
        content = f"""
{frontmatter}

# {term}

> [!note]
> 本页是历史术语或兼容入口，用于承接旧笔记中的链接，并跳转到当前专题结构。

## 关联专题

{links}

## 返回导航

- 上级：[[MOC-总索引]]
"""
        write_text(BRIDGE_DIR / f"{term}.md", content)


def update_processed_files(files: list[dict[str, object]]) -> None:
    existing_payload = read_json_file(META_PATH) if META_PATH.exists() else {}
    payload = {
        "project_root": str(PROJECT_ROOT),
        "obsidian_vault": str(VAULT_ROOT),
        "project_roots": [str(path) for path in discover_project_roots()],
        "skip_extensions": sorted(SKIP_EXTS),
        "skip_name_keywords": SKIP_NAME_KEYWORDS,
        "seed_mode": "content_full_sync",
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "last_successful_run_at": existing_payload.get("last_successful_run_at"),
        "files": [],
    }

    for info in files:
        payload["files"].append(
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
                "creation_time": info["creation_time"].strftime("%Y-%m-%d %H:%M:%S"),
                "last_write_time": info["last_write_time"].strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "processed_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "classification": LAYER_ORDER[info["layer"]],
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

    write_text(META_PATH, json.dumps(payload, ensure_ascii=False, indent=2))


def create_handoff_bridge() -> None:
    handoff_path = VAULT_ROOT / "2026年7月31日handoff赢科研发费用计价扣除.md"
    if not handoff_path.exists():
        return
    text = handoff_path.read_text(encoding="utf-8")
    marker = "- 返回新版总索引：[[MOC-总索引]]"
    if marker in text:
        return
    append_text = """

## 十五、索引更新

- 上级：[[MOC-总索引]]
"""
    handoff_path.write_text(text.rstrip() + append_text + "\n", encoding="utf-8")


def main() -> None:
    clean_generated_outputs()
    ensure_dirs()
    files = scan_files()
    content_by_topic = create_content_notes(files)
    source_by_topic = create_source_notes(files)
    evidence_groups = build_evidence_groups(files)
    evidence_by_topic = create_evidence_notes(evidence_groups)
    create_topic_notes(files, source_by_topic, content_by_topic, evidence_by_topic)
    create_moc_notes(files)
    create_company_pages(files, evidence_groups)
    create_directory_indexes(files)
    create_total_indexes(files)
    create_bridge_notes()
    update_processed_files(files)
    create_handoff_bridge()
    print(
        json.dumps(
            {
                "scanned_files": len(files),
                "content_notes": len(files),
                "high_value_notes": sum(1 for item in files if item["high_value"]),
                "evidence_notes": len(evidence_groups),
                "directory_indexes": len(
                    {item["directory_note"].stem for item in files}
                ),
                "companies": len(
                    {
                        str(item["company"])
                        for item in files
                        if item["material_scope"] == "company" and item["company"]
                    }
                ),
                "shared_files": sum(
                    1 for item in files if item["material_scope"] == "shared"
                ),
                "unresolved_files": sum(
                    1 for item in files if item["material_scope"] == "unresolved"
                ),
                "topics": len(TOPIC_DEFS),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
