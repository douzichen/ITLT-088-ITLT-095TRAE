# ITLT-088 → ITLT-095 TRAE 能力交接仓

本仓库是设备 **ITLT-088** 上「高新、研发费用加计扣除知识库项目」全部功能与能力的交接载体，供设备 **ITLT-095** 上的 TRAE 克隆后接手全部任务。

- 交接日期：2026-12-24
- 来源设备：ITLT-088（项目工作目录 `D:\桌面文件\2026赢科`，知识库总仓 `E:\Obsidian\高新、研发费用加计扣除仓`）
- 目标设备：ITLT-095（路径可能不同，见 `docs/路径适配指南.md`）
- 当前基线：audit `ok:true`，`source_files = tracked_files = 1880`，`broken_links = 0`，`ambiguous_links = 0`，`placeholder_content = 0`

## 目录结构

| 目录 | 内容 | 说明 |
|---|---|---|
| `project/` | 能力层：规则、skill、脚本、设计文档 | 镜像 088 的 `D:\桌面文件\2026赢科` 中非机密能力文件 |
| `vault/` | 笔记层：Obsidian 笔记（`.md` + `.canvas`，2551 个文件） | 镜像 088 总仓的笔记结构，**不含**原始 PDF/Excel/图片、不含 `.meta/processed-files.json` 台账 |
| `docs/` | 交接文档 | 接手手册、能力清单、SOP、路径适配、验收清单、离线迁移清单、待确认事项 |
| `tools/` | 095 侧工具 | `adapt_paths.py`（路径适配）、`bootstrap_095.ps1`（一键检查）、`push_notes_to_repo.py`（归档后同步推送） |

## 095 接手五步

1. **克隆仓库**：`git clone https://github.com/douzichen/ITLT-088-ITLT-095TRAE.git`
2. **离线取得机密材料与台账**（不在本仓库，见 `docs/机密材料离线迁移清单.md`）：
   - 088 总仓 `E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\`（企业原始 PDF/Excel/图片，约 1.13GB）
   - 088 总仓 `E:\Obsidian\高新、研发费用加计扣除仓\.meta\processed-files.json`（增量台账，1880 条）
   - 088 总仓 `.meta\pdf-ocr-cache*`（OCR 缓存，可选）
3. **落位**：把 `project/` 拷到 095 的项目工作目录（如 `D:\桌面文件\2026赢科`），把 `vault/` 与离线材料合并为 095 的 Obsidian 总仓（如 `E:\Obsidian\高新、研发费用加计扣除仓`）
4. **路径适配**：`python tools/adapt_paths.py --vault-root "<095总仓路径>" --project-root "<095项目路径>" --apply`
5. **验收**：`python "<095项目路径>\scripts\audit_obsidian_wiki.py"`，核对 `ok:true` 且统计与基线一致（见 `docs/验收清单.md`）

## 数据边界（重要）

- 本仓库为 **Public（公开）**。按用户 2026-12-24 决定：仓库只含**能力层 + 全部 Obsidian 笔记**，**不推送**赢科客户原始材料（审计报告、研发合同、人工成本、开票清单、发票附件等约 1.13GB）与 `.meta` 台账。
- 笔记中仍含客户相关表述（项目名、报告名等），仅按用户明确指令入库；如需对外分享，请先按通用规则库 `rules/08`「脱敏判定标准」处理，或把仓库改为私有。
- 之后 088 每归档一篇新文章，会把新增笔记同步推送到本仓库（见 `project/项目任务规则.md` 规则九、`tools/push_notes_to_repo.py`）。

## 阅读顺序（095 的 TRAE）

1. `docs/095接手手册.md`（五要素交接 + 操作步骤）
2. `project/agent.md`（执行总规范，置顶）
3. `project/项目任务规则.md`（规则一~九）
4. `project/.trae/skills/obsidian-llm-wiki-sync/SKILL.md`（归档 skill）
5. `docs/能力清单.md` → `docs/标准作业流程SOP.md` → `docs/路径适配指南.md` → `docs/验收清单.md`
