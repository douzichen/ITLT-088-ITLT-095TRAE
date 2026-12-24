---
title: 2026-08-03 增量同步窗口改造设计
date: 2026-08-03
status: active
type: design
---

# 2026-08-03 增量同步窗口改造设计

## 1. 设计边界

本次改造只处理以下内容：

1. 把“当天新增且未处理过”改为“上次成功运行之后新增、且未入台账”。
2. 更新增量扫描辅助脚本 `scan_new_files.py`。
3. 更新 `obsidian-llm-wiki-sync` 的 `SKILL.md`。
4. 更新 `automation-prompt.md`。
5. 更新项目 `README.md` 中的自动化同步说明。
6. 约定 `processed-files.json` 顶层新增 `last_successful_run_at`。

本次改造不处理以下内容：

1. 不扩展主生成脚本的调用入口。
2. 不做全量重建。
3. 不调整企业识别逻辑。
4. 不新增独立状态文件。

## 2. 应用场景

当前自动化链路是：

1. agent 读取外部链接内容。
2. agent 把文件落到 `D:\桌面文件\2026赢科\每日追加文件`。
3. 定时任务调用 `obsidian-llm-wiki-sync`。
4. skill 扫描增量文件并同步到 Obsidian 仓。

现有“当天新增”规则会漏掉以下情况：

1. 文件在前一天白天落地。
2. 定时任务在次日运行。
3. 文件日期不再等于运行当天。

改造目标是：

1. 让定时任务按“上次成功运行时间窗口”扫描。
2. 让白天新增、晚上执行或跨天执行的场景都不会漏。

## 3. 核心规则

增量扫描的唯一业务口径改为：

1. 文件必须位于 `D:\桌面文件\2026赢科` 目录树下。
2. 文件不能属于跳过范围。
3. 文件路径不能已经存在于 `processed-files.json` 的 `files[].path` 中。
4. 文件时间必须晚于 `last_successful_run_at`。

## 4. 台账字段约定

`processed-files.json` 顶层新增：

1. `last_successful_run_at`

字段含义：

1. 表示上一次完整成功执行同步任务的时间。
2. 只有本次任务全部成功后，才允许刷新该字段。

已有字段继续保留：

1. `updated_at`
2. `files`

两者关系：

1. `updated_at` 表示台账最后写入时间。
2. `last_successful_run_at` 表示最近一次成功同步完成时间。

## 5. 扫描判定规则

### 5.1 增量时间来源

扫描脚本启动后，先读取 `processed-files.json`。

优先使用：

1. `last_successful_run_at`

如果该字段不存在，再进入首次运行回退逻辑。

### 5.2 文件时间判定

每个候选文件按以下优先级取比较时间：

1. 优先使用 `CreationTime`
2. 如果 `CreationTime` 不可靠或不可得，则回退到 `LastWriteTime`

只有当该时间严格晚于 `last_successful_run_at` 时，文件才进入本次候选队列。

### 5.3 去重规则

即使文件时间符合条件，只要路径已经出现在 `files[].path` 中，也不得重复进入处理队列。

## 6. 首次运行回退策略

如果 `processed-files.json` 中不存在 `last_successful_run_at`，本次改造采用以下回退策略：

1. 扫描所有未被跳过且未入台账的文件。

本次不采用“按今天新增”回退。

原因：

1. “按今天新增”仍会漏掉在切换规则之前已经落地、但尚未入台账的文件。
2. “未入台账全量候选”更符合“稳定不漏”的目标。

## 7. 成功写回规则

本次任务全部成功后，才执行以下写回动作：

1. 把本次新增文件追加写入 `files`。
2. 更新 `updated_at`。
3. 更新 `last_successful_run_at`。

如果任务中途失败：

1. 不更新 `last_successful_run_at`。

## 8. 文档同步要求

### 8.1 `SKILL.md`

需要把以下表述全部替换：

1. “当天新增且未处理过”
2. “今天新增”

统一改成：

1. “上次成功运行之后新增、且未处理过”

并补充：

1. `last_successful_run_at` 的含义
2. 首次运行回退规则
3. 只有成功完成后才更新运行时间

### 8.2 `automation-prompt.md`

需要把自动化任务的扫描口径改成：

1. 读取 `processed-files.json`
2. 基于 `last_successful_run_at` 识别本次增量
3. 首次运行时扫描未入台账文件

### 8.3 `README.md`

需要把“自动化同步机制”改成时间窗口口径，而不是“当天新增”口径。

## 9. 最小改造文件

本次只改以下文件：

1. `D:\桌面文件\2026赢科\scan_new_files.py`
2. `D:\桌面文件\2026赢科\.trae\skills\obsidian-llm-wiki-sync\SKILL.md`
3. `D:\桌面文件\2026赢科\.trae\skills\obsidian-llm-wiki-sync\automation-prompt.md`
4. `D:\桌面文件\2026赢科\README.md`

## 10. 验收标准

改造完成后，至少满足以下条件：

1. 文档中不再把“今天新增”作为唯一增量判定规则。
2. `scan_new_files.py` 可以读取 `processed-files.json` 顶层的 `last_successful_run_at`。
3. 当 `last_successful_run_at` 存在时，只返回该时间之后新增且未入台账的文件。
4. 当 `last_successful_run_at` 缺失时，返回未入台账的候选文件。
5. 整套自动化口径与 README、skill、automation prompt 保持一致。

## 11. 结论

本次改造的核心不是调整定时任务时间，而是把增量窗口从“自然日”改成“上次成功运行时间”。

这样做可以满足“稳定不漏”的目标，同时把改动范围控制在扫描脚本和文档层。
