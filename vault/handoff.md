# 项目交接说明

本文档用于给后继者快速接手本项目。

本文档聚焦三件事：

1. 这个项目现在到底做到了什么程度
2. 当前稳定状态是什么
3. 后续继续开发时最应该注意什么

## 1. 项目一句话说明

本项目用于把高新技术企业认定、研发费用加计扣除相关的共享政策材料和企业材料，自动整理为 Obsidian + LLM 可读、可跳转、可审查的知识库。

## 2. 当前稳定状态

当前稳定根路径：

- 总仓：`E:\Obsidian\高新、研发费用加计扣除仓`
- 项目目录：`D:\桌面文件\2026赢科`

当前稳定交付状态：

1. 主脚本、增量扫描脚本、审查脚本都已改到总仓模型
2. 企业项目目录、`每日追加文件`、`shared / company / unresolved` 已落地
3. 企业识别已改为“企业专区目录自动发现 + company-registry.json 补充”
4. 知识库已完成一轮稳定重建
5. 审查脚本当前结果为 `ok = true`

当前稳定审查结果文件：

1. `D:\桌面文件\2026赢科\audit_after_ocr_fix.json`
2. `D:\桌面文件\2026赢科\audit_obsidian_wiki_after_bridge_fix.json`

当前稳定结果摘要：

1. `source_files = 796`
2. `tracked_files = 796`
3. `content_notes = 796`
4. `broken_links = 0`
5. `ambiguous_links = 0`

## 3. 本轮已完成工作

### 3.1 架构层

已完成以下架构升级：

1. 从单项目、单企业、单来源路径模型，升级到总仓模型
2. 引入企业项目目录概念
3. 引入“起步搭建区 + 每日追加文件”双输入区模型
4. 引入 `shared / company / unresolved` 三类分流模型

### 3.2 文档与规则层

已完成以下文档同步：

1. `README.md`
2. `handoff.md`
3. `MOC总索引.md`
4. `docs\superpowers\specs\2026-08-03-automation-closed-loop-development-design.md`
5. `.\.trae\skills\obsidian-llm-wiki-sync\SKILL.md`
6. `.\.trae\skills\obsidian-llm-wiki-sync\automation-prompt.md`

### 3.3 脚本层

已完成以下脚本改造：

1. `scripts\build_obsidian_wiki.py`
2. `scan_new_files.py`
3. `scripts\audit_obsidian_wiki.py`

### 3.4 链接与导航层

已完成以下闭环修复：

1. 坏链接桥接页修复
2. 企业页和企业 MOC 修复
3. 总索引统计修复
4. 台账字段与页面生成逻辑对齐

### 3.5 OCR 层

已完成以下 OCR 防卡改造：

1. OCR 临时目录迁移到总仓 `.meta`
2. OCR 成功缓存
3. OCR 失败/跳过缓存
4. OCR 页数、体积、超时门槛
5. 相同 PDF 不再在每次全量重跑时重复 OCR

### 3.6 税种分区层（2026-11-04 新增）

已完成以下税种分区基底搭建：

1. 新建执行总规范 `agent.md`（路径 A 并存规则置顶）
2. 总仓顶层新建 `增值税\` 目录，按三件套规格（MOC + Canvas + 笔记）搭建
3. 迁入 5 篇增值税笔记：内容页 3、来源页 1、专题 1（用户指定范围，存量其余不动）
4. 新建 `增值税\MOC-增值税.md`
5. 新建知识图谱 `增值税\增值税知识图谱.canvas`（五层分色 19 节点 12 连线）
6. 新建跨税种总览 `00 总索引\税种知识图谱总览.canvas`（9 节点 5 连线）
7. 三个脚本的 `VAULT_SKIP_TOPS` 加入税种目录清单（增值税、企业所得税、房产税、土地使用税、个人所得税、印花税）
8. 审查脚本 `md_by_stem` 接入 `.canvas` 文件，笔记可用 `[[图谱名]]` 引用 Canvas 不再被判坏链接
9. 同步更新 `README.md`、`MOC总索引.md`、`项目任务规则.md`、`SKILL.md`、`automation-prompt.md`、仓内 `MOC-总索引.md`

## 4. 核心文件地图

### 4.1 核心脚本

1. `D:\桌面文件\2026赢科\scripts\build_obsidian_wiki.py`
   - 主扫描 / 生成脚本
2. `D:\桌面文件\2026赢科\scan_new_files.py`
   - 增量扫描脚本
3. `D:\桌面文件\2026赢科\scripts\audit_obsidian_wiki.py`
   - 审查脚本

### 4.2 核心配置与台账

1. `E:\Obsidian\高新、研发费用加计扣除仓\.meta\company-registry.json`
2. `E:\Obsidian\高新、研发费用加计扣除仓\.meta\processed-files.json`
3. `E:\Obsidian\高新、研发费用加计扣除仓\.meta\pdf-ocr-cache-index.json`

### 4.3 核心 skill 文件

1. `D:\桌面文件\2026赢科\.trae\skills\obsidian-llm-wiki-sync\SKILL.md`
2. `D:\桌面文件\2026赢科\.trae\skills\obsidian-llm-wiki-sync\automation-prompt.md`

### 4.4 核心设计文档

最重要的一份设计稿：

1. `D:\桌面文件\2026赢科\docs\superpowers\specs\2026-08-03-automation-closed-loop-development-design.md`

其次建议补读：

1. `2026-08-03-material-routing-two-layer-input-design.md`
2. `2026-08-03-incremental-sync-window-design.md`
3. `2026-08-03-multi-company-enterprise-registry-design.md`

## 5. 当前运行口径

### 5.1 稳定事实

当前应默认相信以下事实：

1. 总仓是唯一稳定根路径
2. 企业项目目录是材料输入域
3. 共享知识结构在总仓顶层
4. `每日追加文件` 采用混合模式分流
5. 企业识别不能写死
6. 增量必须基于 `last_successful_run_at`
7. **路径 A 并存规则（置顶）**：存量文件不动，新增笔记按税种入仓，源文件永远留 `每日追加文件` 输入区
8. 税种目录只放生成笔记；新增税种目录必须同步三个脚本的 `VAULT_SKIP_TOPS`

### 5.2 跳过规则

以下文件仍然必须跳过：

1. `.xlsx`
2. `.xls`
3. `.jpg`
4. `.jpeg`
5. `.png`
6. 文件名包含 `劳动合同`
7. 文件名包含 `借调协议`
8. 文件名包含 `借调合同`

## 6. 已知注意事项

### 6.1 关于 OCR

当前代码已经解决“PDF OCR 把全量重跑拖死”的主要问题。

但要注意：

1. 带 OCR 的全量重跑仍可能比较慢
2. OCR 现在会先看页数、体积和缓存
3. 如果只是要快速恢复结构，允许临时关闭 OCR

### 6.2 关于全量重跑

`build_obsidian_wiki.py` 会先清理生成结果，再重新写入。

因此：

1. 不要在未确认脚本能稳定跑完时中途长时间停在半成品状态
2. 如果只是想验证逻辑，优先做小范围测试
3. 如果要恢复稳定状态，可以临时关闭 OCR 再重建一遍
4. **重建与税种目录的冲突**：全量重建可能在旧路径（`91 内容页` / `90 来源材料索引` / `01`）重新生成已迁入税种目录的同名笔记，造成同名双份和歧义链接。重建前核对 `agent.md` 中的 5 篇迁移清单，重建后清理旧位副本并复跑审查

### 6.3 关于 audit

`audit_obsidian_wiki.py` 现在已经理解：

1. `project_root`
2. `source_zone`
3. `material_scope`
4. `scope_match_type`
5. `shared` 不强制绑定企业 MOC

所以如果后续 audit 再报大量这类字段错误，优先怀疑：

1. 台账回写逻辑被改坏
2. build 脚本未完整跑完
3. 生成结果与台账不是同一轮产物

## 7. 推荐接手顺序

后继者建议按这个顺序接手：

1. 先读 `agent.md`（执行总规范，路径 A 并存规则置顶）
2. 再读 `README.md`
3. 再读 `handoff.md`
4. 再读 `MOC总索引.md`
5. 再读最新设计文档
6. 再看 `build_obsidian_wiki.py`
7. 最后再看 `scan_new_files.py` 与 `audit_obsidian_wiki.py`

## 8. 常用命令

### 全量构建

```powershell
python "D:\桌面文件\2026赢科\scripts\build_obsidian_wiki.py"
```

### 关闭 OCR 的全量构建

```powershell
$env:WIKI_PDF_OCR='0'
python "D:\桌面文件\2026赢科\scripts\build_obsidian_wiki.py"
```

### 增量扫描

```powershell
python "D:\桌面文件\2026赢科\scan_new_files.py"
```

### 审查

```powershell
python "D:\桌面文件\2026赢科\scripts\audit_obsidian_wiki.py"
```

## 9. 后续最值得继续做的事

如果后继者继续推进，优先级建议如下：

1. 提升 OCR 命中率和扫描件提取质量
2. 把 OCR 缓存策略写入 README / 自动化运行说明
3. 把定时自动化运行参数固化到 Work 任务中
4. 继续验证新增企业接入场景
5. 进一步减少对全量重跑的依赖
6. 按 `agent.md` 三件套规格建立其余税种目录（企业所得税、房产税、土地使用税、个人所得税、印花税）
7. 让 build 脚本感知税种目录迁移清单，消除全量重建后旧路径复活同名笔记的问题

## 10. 结论

当前项目已经不是一个“只会批量转 Markdown”的脚本仓。

当前项目已经具备：

1. 多企业知识库输入模型
2. 自动分流
3. 增量台账
4. 内容页生成
5. 企业页与总索引维护
6. 审查闭环
7. OCR 防卡机制

后继者接手时，不需要再从“怎么设计”开始。

后继者可以直接从“怎么继续提高质量和自动化稳定性”开始。
