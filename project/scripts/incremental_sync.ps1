# Incremental sync script for new daily append files
$ErrorActionPreference = "Stop"
$VAULT = "E:\Obsidian\高新、研发费用加计扣除仓"
$META = "$VAULT\.meta\processed-files.json"
$NOW = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
$TODAY = Get-Date -Format "yyyy-MM-dd"

# Files to process (full paths)
$NEW_FILES = @(
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.05_2026年高新技术企业研发费用归集操作手册.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.05委外研发合规管理与风险防范.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.06研发活动认定标准与加计扣除合规指引【重要】.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.06赢科研发项目不相符内容与认定标准对照清单【重要】.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.07赢科研发项目技术创新成果报告_V3审查与修改前后风险评估.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.07赢科研发项目技术创新成果报告_税务稽查审查意见.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10V4版补充文档与08.08审查意见逐项对比分析.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10四个必保研发项目_补充文档修订版综合审查比对总表.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10研发活动认定标准与加计扣除合规指引.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10赢科研发项目不相符内容与认定标准对照清单.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10赢科研发项目技术创新成果报告_V3审查与修改前后风险评估.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10赢科研发项目技术创新成果报告_V3补充审查与详细说明框架填充.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10赢科研发项目技术创新成果报告_税务稽查审查意见.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10项目一_汽车服务生态_修订版与税务稽查审查.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10项目三_整车及经销商保险科技赋能_修订版与税务稽查审查.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10项目二_车险生态数字赋能_修订版与税务稽查审查.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.10项目四_赢科全链路数据中台_修订版与税务稽查审查.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.11四个项目创新性独特性与研发活动符合性深度审查报告.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.12对公账户三类违规情形与合规申报指引.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\2026.08.12研发活动边界判定与费用归集指引.md",
    "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层\四个项目V4创新性与独特性税务稽查标准评估.md"
)

$CONTENT_DIR = "$VAULT\91 内容页\法规政策与案例"
$SOURCE_DIR = "$VAULT\90 来源材料索引\法规政策与案例"

# Ensure directories exist
if (-not (Test-Path $CONTENT_DIR)) { New-Item -ItemType Directory -Path $CONTENT_DIR -Force | Out-Null }
if (-not (Test-Path $SOURCE_DIR)) { New-Item -ItemType Directory -Path $SOURCE_DIR -Force | Out-Null }

# Helper: compute short hash
function Get-ShortHash($inputString) {
    $sha = [System.Security.Cryptography.SHA256]::Create()
    $bytes = [System.Text.Encoding]::UTF8.GetBytes($inputString)
    $hash = [System.BitConverter]::ToString($sha.ComputeHash($bytes)).Replace("-", "").ToLower()
    return $hash.Substring(0, 8)
}

# Helper: sanitize filename for wiki link
function Get-ShortName($fileName) {
    $name = [System.IO.Path]::GetFileNameWithoutExtension($fileName)
    # Remove special chars that might break wiki links
    $name = $name -replace '[\[\]|#^]', ''
    return $name
}

# Read existing ledger
$ledger = Get-Content $META -Raw -Encoding UTF8 | ConvertFrom-Json

$results = @()
$processedCount = 0

foreach ($filePath in $NEW_FILES) {
    if (-not (Test-Path $filePath)) {
        Write-Host "SKIP (not found): $filePath"
        continue
    }

    $file = Get-Item $filePath
    $name = $file.Name
    $ext = $file.Extension.ToLower()
    $size = $file.Length
    $creationTime = $file.CreationTime.ToString("yyyy-MM-dd HH:mm:ss")
    $lastWriteTime = $file.LastWriteTime.ToString("yyyy-MM-dd HH:mm:ss")
    $shortName = Get-ShortName $name
    $hash = Get-ShortHash $name
    $contentNoteName = "内容-$shortName-$hash"
    $sourceNoteName = "来源-$shortName"

    Write-Host "Processing: $name"

    # Read file content
    $rawContent = Get-Content $filePath -Raw -Encoding UTF8
    if ($rawContent.Length -gt 3000) {
        $summary = $rawContent.Substring(0, [Math]::Min(2000, $rawContent.Length)) + "`n`n...（内容过长，已截断，请查看原文件）"
    } else {
        $summary = $rawContent
    }

    # === Create Content Page ===
    $contentPage = @"
---
title: $contentNoteName
date: $TODAY
tags:
  - content
  - 法规政策与案例
  - shared
source: $filePath
category: 财税知识
status: 已整理
type: content
layer: 法规政策与案例
project_root: 2026赢科
source_zone: daily_append
material_scope: shared
scope_match_type: subdirectory
company_status: not_applicable
aliases:
  - $shortName
---

# $contentNoteName

> [!abstract]
> 本页用于承载源文件 `$name` 的 Markdown 内容，便于在 Obsidian / LLM 查询过程中直接查看正文。

## 一、文件入口

- 原始文件路径：`$filePath`
- 所属项目目录：`2026赢科`
- 来源分区：`daily_append`（每日追加文件 → 共享知识层）
- 文件类型：`$ext`
- 打开原文件：[打开仓内原文件](<../../2026赢科/每日追加文件/共享知识层/$name>)
- 上级：[[MOC-法规政策与案例]]
- 上级：共享知识层（无企业 MOC）

## 二、关联导航

- 来源：[[$sourceNoteName]]
- 本文件未进入批次证据页。
- 上级：[[MOC-总索引]]
- 所属专题：
  - [[专题-研发费用加计扣除政策]]
  - [[专题-研发活动认定与合规]]

## 三、内容摘要

> 本文件来自 `每日追加文件\共享知识层`，由自动化增量同步生成。以下为正文内容摘录。

## 四、正文内容

$summary

## 五、归档信息

- 整理时间：$TODAY
- 来源链接：[$name](<../../2026赢科/每日追加文件/共享知识层/$name>)
- 文档状态：已整理
- 处理批次：增量同步 $NOW
"@

    $contentPath = "$CONTENT_DIR\$contentNoteName.md"
    $contentPage | Out-File -FilePath $contentPath -Encoding UTF8 -NoNewline
    Write-Host "  -> Content: $contentNoteName.md"

    # === Create Source Page ===
    $sourcePage = @"
---
title: $sourceNoteName
date: $TODAY
tags:
  - source
  - 法规政策与案例
  - shared
source: $filePath
category: 财税知识
status: 已整理
type: source
layer: 法规政策与案例
project_root: 2026赢科
source_zone: daily_append
material_scope: shared
scope_match_type: subdirectory
company_status: not_applicable
aliases:
  - $shortName
---

# $sourceNoteName

> [!abstract]
> 本页是源文件 `$name` 的来源说明页，用于承接分类、价值判断和跳转入口。

## 一、来源信息

- 原始文件：`$filePath`
- 所属项目目录：`2026赢科`
- 来源分区：`daily_append`（每日追加文件 → 共享知识层）
- 文件类型：`$ext`
- 文件大小：`$size` 字节
- 创建时间：`$creationTime`
- 最后修改：`$lastWriteTime`

## 二、归类结果

- 上级：[[MOC-法规政策与案例]]
- 上级：共享知识层（无企业 MOC）
- 所属专题：
  - [[专题-研发费用加计扣除政策]]
  - [[专题-研发活动认定与合规]]

## 三、内容入口

- 内容：[[$contentNoteName]]

## 四、文本摘录

> 本文件来自 `每日追加文件\共享知识层`，由自动化增量同步生成。

## 五、关联导航

- 上级：[[MOC-总索引]]
- 上级：[[MOC-法规政策与案例]]
"@

    $sourcePath = "$SOURCE_DIR\$sourceNoteName.md"
    $sourcePage | Out-File -FilePath $sourcePath -Encoding UTF8 -NoNewline
    Write-Host "  -> Source: $sourceNoteName.md"

    # Track result
    $results += @{
        path = $filePath
        project_root = "2026赢科"
        name = $name
        extension = $ext
        size = $size
        creation_time = $creationTime
        last_write_time = $lastWriteTime
        processed_at = $NOW
        classification = "shared"
        material_scope = "shared"
        scope_match_type = "subdirectory"
        company = ""
        candidate_companies = @()
        content_note = "$contentNoteName.md"
        note_targets = @("$contentNoteName.md", "$sourceNoteName.md")
        source_zone = "daily_append"
        vault_path = $filePath
    }
    $processedCount++
}

Write-Host ""
Write-Host "=== Total processed: $processedCount files ==="

# Update ledger
$resultObjects = @()
foreach ($r in $results) {
    $resultObjects += [PSCustomObject]$r
}

# Convert to JSON-compatible format
$newEntries = @()
foreach ($r in $results) {
    $entry = @{}
    foreach ($key in $r.Keys) {
        $entry[$key] = $r[$key]
    }
    $newEntries += $entry
}

# Add new entries to existing files array
$existingFiles = @($ledger.files)
foreach ($entry in $newEntries) {
    $existingFiles += $entry
}
$ledger.files = $existingFiles
$ledger.last_successful_run_at = $NOW
$ledger.updated_at = $NOW

# Save
$ledger | ConvertTo-Json -Depth 10 | Out-File -FilePath $META -Encoding UTF8 -NoNewline
Write-Host "Ledger updated: last_successful_run_at = $NOW"
Write-Host "Done!"