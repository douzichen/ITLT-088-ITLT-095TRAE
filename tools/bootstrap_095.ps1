param(
    [Parameter(Mandatory=$true)][string]$VaultRoot,
    [Parameter(Mandatory=$true)][string]$ProjectRoot,
    [string]$OldVault = "E:\Obsidian\高新、研发费用加计扣除仓",
    [string]$OldProject = "D:\桌面文件\2026赢科"
)

$ErrorActionPreference = "Stop"
Write-Output "=== 095 接手自检 ==="

# 1. Python 与依赖
python --version
python -c "import PIL; print('Pillow', PIL.__version__)" 2>$null
if ($LASTEXITCODE -ne 0) { Write-Output "[warn] 未安装 Pillow：pip install pillow（图片切段转录需要）" }
git --version

# 2. 关键路径检查
$ledger = Join-Path $VaultRoot ".meta\processed-files.json"
$checks = @(
    $VaultRoot,
    $ProjectRoot,
    $ledger,
    (Join-Path $VaultRoot "00 总索引\MOC-总索引.md"),
    (Join-Path $ProjectRoot "scripts\audit_obsidian_wiki.py"),
    (Join-Path $VaultRoot "2026赢科\每日追加文件\共享知识层")
)
foreach ($c in $checks) {
    if (Test-Path $c) { Write-Output "[ok]   $c" } else { Write-Output "[MISS] $c" }
}

# 3. 路径适配
$adapt = Join-Path $PSScriptRoot "adapt_paths.py"
if (Test-Path $ledger) {
    python $adapt --old-vault $OldVault --old-project $OldProject --vault-root $VaultRoot --project-root $ProjectRoot --project-dir $ProjectRoot --apply
} else {
    Write-Output "[skip] 台账不存在，跳过 adapt_paths（先放入 processed-files.json）"
}

# 4. audit
$audit = Join-Path $ProjectRoot "scripts\audit_obsidian_wiki.py"
if (Test-Path $audit) {
    $env:WIKI_VAULT_ROOT = $VaultRoot
    $env:WIKI_PROJECT_ROOT = $VaultRoot
    $out = python $audit
    $json = $out | ConvertFrom-Json
    Write-Output "audit ok = $($json.ok)"
    Write-Output ("source_files={0} tracked_files={1} content_notes={2} source_notes={3} shared={4} broken={5} ambiguous={6}" -f `
        $json.stats.source_files, $json.stats.tracked_files, $json.stats.content_notes, $json.stats.source_notes, `
        $json.stats.shared_files, $json.stats.broken_links, $json.stats.ambiguous_links)
    if ($json.findings.Count -gt 0) { Write-Output "findings:"; $json.findings | Select-Object -First 10 | ConvertTo-Json -Depth 4 }
} else {
    Write-Output "[MISS] audit 脚本不存在，请先把 project\ 拷到 $ProjectRoot"
}
