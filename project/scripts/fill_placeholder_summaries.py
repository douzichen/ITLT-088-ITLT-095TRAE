# -*- coding: utf-8 -*-
"""C方案：对含placeholder的内容页补写结构化摘要。
- 找出所有含 "当前未提取到可用正文。" 或 "当前文件类型无法稳定提取全文。" 的 内容-*.md 页
- 从 frontmatter 读出 source_path，定位对应的 PDF
- 用 pdfplumber（失败则 pypdf fallback）重新提取文本
- 生成结构化摘要（合同主体、金额、期限、标的等关键字段）
- 将摘要写入内容页，替换占位符文本
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pdfplumber

sys.path.insert(0, str(Path(__file__).parent))
from build_obsidian_wiki import VAULT_ROOT, normalize_text  # noqa: E402

PDF_PLACEHOLDER_A = "当前未提取到可用正文。"
PDF_PLACEHOLDER_B = "当前文件类型无法稳定提取全文。请通过上方原文件链接查看原始内容。"
OTHER_PLACEHOLDER = "当前未提取到可用正文。"


def read_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    fm: dict[str, str] = {}
    in_fm = False
    for line in text.split("\n"):
        if line.strip() == "---":
            in_fm = not in_fm
            continue
        if in_fm:
            m = re.match(r"^(\S[^:]*):\s*(.*)$", line)
            if m:
                fm[m.group(1).strip()] = m.group(2).strip()
    return fm


def extract_pdf_text_pdfplumber(path: Path) -> str:
    try:
        with pdfplumber.open(path) as pdf:
            chunks = []
            for page in pdf.pages:
                t = page.extract_text()
                if t:
                    chunks.append(t)
            return normalize_text("\n\n".join(chunks))
    except Exception:
        return ""


def extract_structured_summary(text: str, filename: str) -> str:
    """从PDF文本中提取关键字段，生成结构化摘要。"""
    lines = text.split("\n")

    # 尝试提取合同/协议类关键字段
    parties = []
    amounts = []
    terms = []
    subjects = []

    # 甲方/乙方等当事人
    party_patterns = [
        r"[甲乙丙丁]方[：:\s]*([^,\n，。；;]{2,30})",
        r"当事人[：:\s]*([^,\n，。；;]{2,30})",
        r"签约[方：:\s]*([^,\n，。；;]{2,30})",
    ]
    for pat in party_patterns:
        for line in lines:
            m = re.search(pat, line)
            if m:
                val = m.group(1).strip().rstrip("，。；;,")
                if val and len(val) > 1 and val not in parties:
                    parties.append(val)
                if len(parties) >= 6:
                    break

    # 金额
    amount_patterns = [
        r"[金额定价][：:\s]*([0-9,.\s]+[万千百十亿百万])([^\n，。；;]*?)",
        r"[金额合同额][：:\s]*([0-9,.\s]+[万千百十亿百万])([^\n，。；;]*?)",
        r"人民币[：:\s]*([0-9,.\s]+[万千百十亿百万])([^\n，。；;]*?)",
        r"合同金额[：:\s]*([0-9,.\s]+[万千百十亿百万])([^\n，。；;]*?)",
        r"价款[：:\s]*([0-9,.\s]+[万千百十亿百万])([^\n，。；;]*?)",
        r"费用[：:\s]*([0-9,.\s]+[万千百十亿百万])([^\n，。；;]*?)",
        r"[金额][是：:=]*\s*([0-9,.]+\s*(?:元|万元|亿元))",
    ]
    for pat in amount_patterns:
        for line in lines:
            m = re.search(pat, line)
            if m:
                val = (m.group(1) + (m.group(2) if m.lastindex and m.group(2) else "")).strip()
                val = re.sub(r"\s+", "", val)
                if val and len(val) > 2 and val not in amounts:
                    amounts.append(val)
                if len(amounts) >= 5:
                    break

    # 期限
    term_patterns = [
        r"[期限有效期][：:\s]*([^\n，。；;]{2,50})",
        r"[合同期限][：:\s]*([^\n，。；;]{2,50})",
        r"[有效期][：:\s]*([^\n，。；;]{2,50})",
        r"[起始日期生效日][：:\s]*([^\n，。；;]{2,30})",
        r"[截止日期到期日][：:\s]*([^\n，。；;]{2,30})",
        r"[期限][是：=\s]*\s*([0-9]+\s*(?:年|月|日))",
    ]
    for pat in term_patterns:
        for line in lines:
            m = re.search(pat, line)
            if m:
                val = m.group(1).strip().rstrip("，。；;,")
                if val and val not in terms:
                    terms.append(val)
                if len(terms) >= 5:
                    break

    # 标的/内容
    subject_patterns = [
        r"[标的][：:\s]*([^\n，。；;]{2,60})",
        r"[服务内容][：:\s]*([^\n，。；;]{2,60})",
        r"[合作内容][：:\s]*([^\n，。；;]{2,60})",
        r"[项目名称][：:\s]*([^\n，。；;]{2,60})",
        r"[协议名称][：:\s]*([^\n，。；;]{2,60})",
    ]
    for pat in subject_patterns:
        for line in lines:
            m = re.search(pat, line)
            if m:
                val = m.group(1).strip().rstrip("，。；;,")
                if val and val not in subjects:
                    subjects.append(val)
                if len(subjects) >= 3:
                    break

    # 签订日期
    date_patterns = [
        r"[签订日期签署日][：:\s]*([0-9]{4}[年-/][0-9]{1,2}[月-/][0-9]{1,2}日?)",
        r"[日期][：:\s]*([0-9]{4}[年-/][0-9]{1,2}[月-/][0-9]{1,2}日?)",
        r"(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}日?)",
    ]
    sign_date = ""
    for pat in date_patterns:
        for line in lines[:30]:
            m = re.search(pat, line)
            if m:
                sign_date = m.group(1).strip()
                break
        if sign_date:
            break

    # 构建摘要
    parts = []
    if parties:
        parts.append(f"**当事人：** {', '.join(parties[:6])}")
    if amounts:
        parts.append(f"**金额：** {', '.join(amounts[:3])}")
    if terms:
        parts.append(f"**期限：** {', '.join(terms[:3])}")
    if subjects:
        parts.append(f"**标的/内容：** {', '.join(subjects[:3])}")
    if sign_date:
        parts.append(f"**签订日期：** {sign_date}")

    if not parts:
        # 无任何关键字段时，取文本前200字作为摘要
        preview = text[:200].strip()
        if len(preview) < 50:
            preview = text[:100].strip()
        return f"**文件摘要：** {preview}"

    summary = "\n".join(parts)
    # 添加原文预览片段
    preview = text[:300].strip()
    if preview and len(preview) > 30:
        summary += f"\n\n**原文节选：** {preview}..."
    return summary


def extract_metadata_from_filename(filename: str) -> dict[str, str]:
    """从文件名提取关键字段，用于生成结构化元数据摘要。"""
    meta: dict[str, str] = {}
    # 证书类：持有人、证书名称
    cert_match = re.search(r"(\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]*)", filename)
    if cert_match:
        meta["日期"] = cert_match.group(1).replace("/", "年").replace("年", "年")
    # 发票类
    invoice_match = re.search(r"(发票|INVOICE|invoice)", filename, re.I)
    if invoice_match:
        meta["类型"] = "发票"
    # 合同/协议
    contract_match = re.search(r"(合同|协议|合约)", filename, re.I)
    if contract_match:
        meta["类型"] = "合同/协议"
    # 验收报告
    report_match = re.search(r"(验收|报告|鉴定|评估|审计|核查|评审)", filename, re.I)
    if report_match:
        meta["类型"] = "报告"
    # 资质/证书
    qual_match = re.search(r"(资质|证书|证明|认证|许可证|执照)", filename, re.I)
    if qual_match:
        meta["类型"] = "资质/证书"
    # 制度/办法/规定
    system_match = re.search(r"(制度|办法|规定|细则|指引|规范|规程)", filename, re.I)
    if system_match:
        meta["类型"] = "制度规范"
    # 通知/公告
    notice_match = re.search(r"(通知|公告|通告|函)", filename, re.I)
    if notice_match:
        meta["类型"] = "通知/公告"
    return meta


def generate_filename_summary(filename: str, meta: dict[str, str]) -> str:
    """从文件名+元数据生成结构化摘要。"""
    parts = []
    ftype = meta.get("类型", "文件")
    date = meta.get("日期", "")
    # 解析文件名核心（去掉日期和扩展名后的部分）
    core = re.sub(r"\d{4}[-/年]\d{1,2}[-/月]\d{1,2}[日]*", "", filename).strip()
    core = re.sub(r"[._\-]", " ", core).strip()
    # 清理常见后缀
    for suffix in ["PDF", "pdf", "扫描件", "扫描"]:
        core = core.replace(suffix, "").strip()
    core = core.rstrip(" ._\\-")

    parts.append(f"**文件类型：** {ftype}")
    if date:
        parts.append(f"**日期：** {date}")
    if core:
        parts.append(f"**文件名称：** {core}")

    # 补充可能的关键词
    keywords = []
    for kw in ["高新", "研发", "加计扣除", "费用", "金额", "比例", "标准", "税率", "申报", "备案"]:
        if kw in filename:
            keywords.append(kw)
    if keywords:
        parts.append(f"**关键标签：** {', '.join(keywords)}")

    return "\n".join(parts)


def process_file(content_path: Path, source_path_str: str) -> tuple[bool, str]:
    """处理单个内容页：提取PDF文本→生成摘要→替换占位符。
    返回 (success, message)
    """
    text = content_path.read_text(encoding="utf-8")

    # 找到占位符位置，替换为摘要
    placeholder = None
    if PDF_PLACEHOLDER_A in text:
        placeholder = PDF_PLACEHOLDER_A
    elif PDF_PLACEHOLDER_B in text:
        placeholder = PDF_PLACEHOLDER_B
    elif OTHER_PLACEHOLDER in text:
        placeholder = OTHER_PLACEHOLDER

    if not placeholder:
        return True, "无占位符，跳过"

    # 定位 source_path
    source_path = source_path_str or ""
    if not source_path:
        return False, "缺少 source_path"

    pdf_path = Path(source_path)
    if not pdf_path.exists():
        # 尝试相对路径
        alt = VAULT_ROOT / source_path
        if alt.exists():
            pdf_path = alt
        else:
            # 在每日追加文件目录中查找
            for root_dir in ["每日追加文件", "高新&研发", "赢科日常咨询问题", "赢科高新复审【全部资料】"]:
                found = list(VAULT_ROOT.rglob(root_dir + "/**/" + pdf_path.name))
                if found:
                    pdf_path = found[0]
                    break
            else:
                return False, f"PDF源文件不存在：{source_path}"

    if pdf_path.suffix.lower() != ".pdf":
        return False, f"非PDF文件：{source_path}"

    # 提取PDF文本
    extracted = extract_pdf_text_pdfplumber(pdf_path)
    if not extracted or len(extracted.strip()) < 10:
        # fallback: pypdf
        from pypdf import PdfReader
        try:
            reader = PdfReader(str(pdf_path))
            chunks = []
            for page in reader.pages:
                t = page.extract_text()
                if t:
                    chunks.append(t)
            extracted = normalize_text("\n\n".join(chunks))
        except Exception:
            pass

    if extracted and len(extracted.strip()) >= 10:
        # 有有效文本，生成结构化摘要
        summary = extract_structured_summary(extracted, pdf_path.name)
        new_text = text.replace(placeholder, summary)
        content_path.write_text(new_text, encoding="utf-8")
        return True, f"已更新（文本提取）：{content_path.name}"

    # === 扫描版PDF后备策略：从文件名提取结构化元数据 ===
    meta = extract_metadata_from_filename(pdf_path.name)
    summary = generate_filename_summary(pdf_path.name, meta)
    new_text = text.replace(placeholder, summary)
    content_path.write_text(new_text, encoding="utf-8")
    return True, f"已更新（文件名元数据）：{content_path.name}"


def main() -> None:
    # 找到所有含占位符的内容页
    md_files = sorted(VAULT_ROOT.rglob("*.md"))
    placeholder_files = [
        p for p in md_files
        if p.name.startswith("内容-")
        and (
            PDF_PLACEHOLDER_A in p.read_text(encoding="utf-8")
            or PDF_PLACEHOLDER_B in p.read_text(encoding="utf-8")
            or OTHER_PLACEHOLDER in p.read_text(encoding="utf-8")
        )
    ]

    print(f"发现 {len(placeholder_files)} 个含占位符的内容页，开始处理...\n")

    success_count = 0
    fail_count = 0
    failures = []

    for content_path in placeholder_files:
        fm = read_frontmatter(content_path)
        source_path = fm.get("source_path", "")
        ok, msg = process_file(content_path, source_path)
        if ok:
            success_count += 1
            print(f"✅ {msg}")
        else:
            fail_count += 1
            failures.append((content_path.name, msg))
            print(f"❌ {msg}")

    print(f"\n处理完成：成功 {success_count}，失败 {fail_count}")
    if failures:
        print("\n失败详情：")
        for name, msg in failures[:20]:
            print(f"  - {name}: {msg}")


if __name__ == "__main__":
    main()
