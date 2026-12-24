# 项目 MOC 总索引

本页是 `D:\桌面文件\2026赢科` 项目目录内的文档导航页。

本页服务对象是后继开发者、维护者和交接人员。

如果你刚接手本项目，请先从本页往下读。

## 1. 首读入口

建议阅读顺序：

1. [[agent]]（执行总规范：税种分区、双向链接、Canvas 图谱四项要求，路径 A 并存规则置顶）
2. [[README]]
3. [[handoff]]
4. [[MOC总索引]]

## 2. 项目说明类文档

### 总览与交接

1. [[README]]
2. [[handoff]]

### 任务与规则

1. [[agent]]
2. [[项目任务规则]]

## 3. 核心设计文档

最重要的设计文档：

1. [[2026-08-03-automation-closed-loop-development-design]]

配套设计文档：

1. [[2026-08-03-material-routing-two-layer-input-design]]
2. [[2026-08-03-incremental-sync-window-design]]
3. [[2026-08-03-multi-company-enterprise-registry-design]]
4. [[2026-07-31-obsidian-llm-wiki-sync-design]]
5. [[2026-07-31-obsidian-wiki-audit-process]]
6. [[2026-07-31-enterprise-layer-design]]

这些文档位于：

- `D:\桌面文件\2026赢科\docs\superpowers\specs`

## 4. 核心脚本入口

### 主脚本

1. `scripts\build_obsidian_wiki.py`
   - 主扫描 / 生成脚本
   - 负责全量构建知识库页面和台账

### 增量扫描

1. `scan_new_files.py`
   - 负责发现总仓下新增且未处理的目标文件

### 审查脚本

1. `scripts\audit_obsidian_wiki.py`
   - 负责审查台账、链接和生成结果

## 5. Skill 与自动化

### Skill 文档

1. `.\.trae\skills\obsidian-llm-wiki-sync\SKILL.md`
2. `.\.trae\skills\obsidian-llm-wiki-sync\automation-prompt.md`

### 自动化说明

自动化当前执行口径：

1. 面向总仓
2. 识别企业项目目录
3. 只扫 `每日追加文件`
4. 基于 `last_successful_run_at` 做增量
5. 先做 `shared / company / unresolved` 分流
6. 再做企业识别

## 6. 配置与台账

### 总仓配置

1. `E:\Obsidian\高新、研发费用加计扣除仓\.meta\company-registry.json`
2. `E:\Obsidian\高新、研发费用加计扣除仓\.meta\processed-files.json`

### OCR 配置与缓存

1. `E:\Obsidian\高新、研发费用加计扣除仓\.meta\pdf-ocr-cache-index.json`
2. `E:\Obsidian\高新、研发费用加计扣除仓\.meta\pdf-ocr-cache`
3. `E:\Obsidian\高新、研发费用加计扣除仓\.meta\pdf-ocr-tmp`

## 7. 运行结果与审查结果

当前项目目录内保留的运行结果文件：

1. `audit_after_ocr_fix.json`
2. `audit_obsidian_wiki_after_bridge_fix.json`
3. `audit_obsidian_wiki_after_rebuild.json`
4. `audit_obsidian_wiki_output.json`
5. `build_scan_summary.json`
6. `scan_new_files_output.txt`

这些文件的作用：

1. 用于回看某一轮脚本执行后的实际状态
2. 用于交接和定位回归问题
3. 不作为知识库正式输入材料

## 8. 当前稳定结论

当前项目的稳定结论如下：

1. 总仓模型已经落地
2. 企业项目目录识别已经落地
3. `每日追加文件` 增量分流已经落地
4. 审查闭环已经跑通
5. OCR 防卡机制已经落地
6. 最新稳定 audit 结果为通过
7. 税种分区基底已建立（`增值税` 目录三件套），与功能分层并存，执行路径 A 规则
8. 税种分区、双向链接、Canvas 图谱的完整执行规范已固化在 [[agent]]
9. **E 仓直写规则（2026-11-04 起，置顶）**：所有提交文件由 Agent 直写 `E:\Obsidian\高新、研发费用加计扣除仓`，不经 D 盘、无需同步脚本；分流/跳过/台账/增量窗口规则全部保留；完整规范见 [[agent]] 第 0.1 节

## 9. 后继者建议动作

如果你是第一次接手，建议这样做：

1. 先读 `agent.md`（执行总规范，路径 A 并存规则置顶）
2. 再读 `README.md`
3. 再读 `handoff.md`
4. 再读最新设计文档
5. 再看三个核心脚本
6. 最后再执行任何重跑命令

## 10. 快速命令入口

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

## 11. 税种分区与知识图谱（2026-11-04 起）

- 执行总规范：[[agent]]（路径 A 并存规则置顶）
- 已建税种：`增值税`（内含 `MOC-增值税`、`增值税知识图谱.canvas`、专题/内容/来源笔记）
- 跨税种总览图谱：`E:\Obsidian\高新、研发费用加计扣除仓\00 总索引\税种知识图谱总览.canvas`
- 规划中税种：企业所得税、房产税、土地使用税、个人所得税、印花税
- 新增税种步骤：建目录三件套（MOC + Canvas + 笔记）→ 同步三个脚本的 `VAULT_SKIP_TOPS` → 补双链 → 更新本文档
- 图谱边界：只画税种内部链路（法规政策 → 专题 → 内容页 → 来源材料 → 索引），不连接 `05 企业专区` 企业材料
