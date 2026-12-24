# 标准作业流程 SOP（088 日常任务实操版）

> 本文件是 088 每轮任务的实操口径（与 `project/agent.md`、`project/项目任务规则.md`、`SKILL.md` 一致）。
> 路径以 088 为例，095 请替换为适配后的路径。

## A. 链接归档流程（微信公众号等，高优先级）

| 步 | 动作 | 要点 |
|---|---|---|
| 1 | **入库审查** | ① 在 `<总仓>\.meta\processed-files.json` 用链接 token（如 `QGSi2lDclqEP5FJljs5MXg`）Grep；② 在 `<项目>\每日追加文件\共享知识层\` 按 token/标题 Grep 文件名。命中即跳过并报告 |
| 2 | **库级分流** | 财税知识库 vs 股票政治经济库（规则一 步骤1.5）；再判税种（增值税/企业所得税/个人所得税/…）或功能层级（01/02/03/04） |
| 3 | **取标题** | `defuddle parse <url> -p title` |
| 4 | **取正文** | `defuddle parse <url> --md` → 写临时文件（`.tmp_build\`）并完整阅读 |
| 5 | **抓原始 HTML** | urllib + UA 头 → 保存 raw.html；正则 `data-src="([^"]+)"` 去重（`&amp;`→`&`）；**defuddle 会漏懒加载图，必须以此为准** |
| 6 | **下载图片** | 逐张下载到 `.tmp_build\`，记录尺寸（PIL） |
| 7 | **切段放大** | 长图按高切 N 段（每段约 700px 高）× 2 倍 LANCZOS 放大；小图整张 ×2 |
| 8 | **视觉转录** | 委派子代理（可 2 个并行）**逐张串行** `Read`，结果 `Write` 到 `.tmp_build\gN_transcript_*.md`，回复只报摘要；主上下文抽验 2–3 张关键切图 |
| 9 | **写源文件** | `<项目>\每日追加文件\共享知识层\2026.<token>_<标题>.md`，含：正文页面文字 + 图片文字逐字转录（Markdown 表格）+ 转录完整性核对表；`shutil.copy2` 到 `<总仓>\2026赢科\每日追加文件\共享知识层\` |
| 10 | **落附件** | `<项目>\每日追加文件\共享知识层\attachments\<批次名>\` 与总仓同名目录双写；仅 `.jpg/.png/.jpeg`（gif 转 png 首帧并删除 gif）；原图 + 切图都留存 |
| 11 | **写内容页 + 来源页** | 写入归属目录（税种目录或 `04 合规指导` 等）；文件名 `内容-<标题>.md` / `来源-<标题>.md`，不带哈希；frontmatter `date` 必填 |
| 12 | **D 盘双写** | Python `shutil.copy2` 复制内容/来源页到 `<项目>\知识库同步\<目录>\`（**禁用 PowerShell Copy-Item**） |
| 13 | **挂链** | ① 专题页收录内容页+来源页；② 层级 MOC 统计 3 项各 +1 并收录；③ `00 总索引\MOC-总索引.md` 4 项各 +1（原始文件数/来源笔记/内容页/共享知识层材料）；④ 专题覆盖数 +1 |
| 14 | **台账追加** | 写脚本读 `processed-files.json` → assert 未存在 → 校验文件存在 → append → 刷新 `updated_at` / `last_successful_run_at` → `json.dump(ensure_ascii=False, indent=1)` |
| 15 | **审计** | `python "<项目>\scripts\audit_obsidian_wiki.py"`，必须 `ok:true`、`findings:[]`、`source_files==tracked_files` |
| 16 | **清理 + 汇报** | 删除 `.tmp_build` 本轮临时文件；中文汇报（生成文件、图片转录覆盖、挂链与统计变化、审计结果） |

### 台账条目模板（shared）

```json
{
  "path": "<总仓>\\2026赢科\\每日追加文件\\共享知识层\\<文件名>",
  "vault_path": "<同上>",
  "name": "<文件名>",
  "extension": ".md",
  "size": 0,
  "creation_time": "YYYY-MM-DD HH:MM:SS",
  "last_write_time": "YYYY-MM-DD HH:MM:SS",
  "processed_at": "YYYY-MM-DD 12:00:00",
  "classification": "<层级名，如 法规政策与案例 / 合规指导 / 增值税>",
  "project_root": "2026赢科",
  "source_zone": "daily_append",
  "material_scope": "shared",
  "scope_match_type": "filename_keyword",
  "company": "",
  "company_status": "not_applicable",
  "company_match_type": "shared",
  "candidate_companies": [],
  "extract_status": "full",
  "content_note": "<内容页名（不含 .md）>",
  "note_targets": ["<内容页名>", "<来源页名>", "<专题名>", "<MOC 名>"],
  "content_hash": "<源文件 sha256>"
}
```

## B. 文件归档流程（PDF/Word/Excel 等）

1. 入库审查（台账 + 目录）
2. 库级分流 → 三分流（shared/company/unresolved）；`company` 才查 `.meta/company-registry.json`，识别不到进 `05 企业专区\00 待识别企业`，不得默认归赢科
3. 跳过规则：`.xlsx .xls .jpg .jpeg .png` 与文件名含 `劳动合同`/`借调协议`/`借调合同`
4. 原始材料放 `<总仓>\<企业项目目录>\每日追加文件\<共享知识层|企业材料>\`
5. 提取正文（PDF 可走 build 脚本 OCR 缓存机制；docx 用 python-docx/解压 XML）→ 生成源文件 MD → 后续同 A 步 9–16

## C. 统计口径速查

| 动作 | 变更 |
|---|---|
| 新增 1 篇源文件（归档成功） | 总索引：扫描原始文件数 +1、高价值来源笔记数 +1、内容页数 +1、共享知识层材料数 +1（企业材料则企业材料数 +1）；层级 MOC：覆盖原始文件数 +1、高价值来源笔记数 +1、内容页数 +1；专题：覆盖情况 +1 |
| 台账 | +1 条 |
| audit 校验 | `source_files == tracked_files`，`shared_files` 与台账 shared 数一致，总索引 5 项数字逐项比对 |

## D. 常见故障速查

| 现象 | 原因 | 处理 |
|---|---|---|
| audit 报 `missing_from_tracked` | 总仓出现未入台账的源文件（如 `.gif`、`.tsv`、临时文件） | gif 转 png 首帧并删 gif；临时文件移出总仓 |
| audit 报台账失效 | 台账 `path` 与磁盘不一致（双反斜杠/盘符变更） | 095 跑 `tools/adapt_paths.py`；避免手工拼 `\\` |
| 坏链 > 0 | 改名未同步入链、文件名含 `#` | 用整条 `[[...]]` 匹配改写；文件名禁 `#` |
| 图片转录错乱 | 主上下文并发读图 | 改子代理串行读；切段放大 2 倍 |
| 双写后 D 盘目录变文件 | PowerShell Copy-Item 目标路径写法问题 | 用 Python `shutil.copy2` |
| 台账写入后中文乱码 | 未用 `encoding='utf-8'` / PowerShell 内联脚本引号问题 | 写 `.py` 文件运行，`ensure_ascii=False` |

## E. 归档后同步交接仓（规则九）

每轮归档完成、audit 通过后执行：

```powershell
python "<项目>\scripts\push_notes_to_repo.py" --message "归档：<文章标题>"
```

脚本会把 088 总仓/项目目录中**新增或变更的笔记（md/canvas）与能力文件**同步进交接仓并 `git add/commit/push`；不推送台账、原始 PDF/Excel/图片、附件图片。
