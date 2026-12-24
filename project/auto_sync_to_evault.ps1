# D盘每日追加文件 → E盘Obsidian仓 自动同步脚本
# 用法: 在 Windows 任务计划程序中创建定时任务，每小时或每天运行此脚本
# 操作: powershell.exe -ExecutionPolicy Bypass -File "D:\桌面文件\2026赢科\auto_sync_to_evault.ps1"

$logFile = "D:\桌面文件\2026赢科\auto_sync.log"
$timeStamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"

function Write-Log {
    param([string]$msg)
    $line = "[$timeStamp] $msg"
    Add-Content -Path $logFile -Value $line
    Write-Host $line
}

Write-Log "========== 开始同步 =========="

$dSrcShared = "D:\桌面文件\2026赢科\每日追加文件\共享知识层"
$dSrcCompany = "D:\桌面文件\2026赢科\每日追加文件\企业类"
$eBase = "E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件"
$eDstShared = Join-Path $eBase "共享知识层"
$eDstCompany = Join-Path $eBase "企业材料"

$skipNames = @(
    "赢科研发项目技术创新成果报告_V3审查与修改前后风险评估.md",
    "赢科研发项目技术创新成果报告_税务稽查审查意见.md",
    "赢科研发项目不相符内容与认定标准对照清单.md",
    "研发活动认定标准与加计扣除合规指引.md"
)

$copied = 0
$skipped = 0
$failed = 0

# 同步共享知识层
if (Test-Path $dSrcShared) {
    Get-ChildItem -Path $dSrcShared -File | ForEach-Object {
        if ($skipNames -contains $_.Name) {
            Write-Log "[跳过-重复] $($_.Name)"
            $skipped++
            return
        }
        $dest = Join-Path $eDstShared $_.Name
        if (Test-Path $dest) {
            Write-Log "[跳过-已存在] $($_.Name)"
            $skipped++
            return
        }
        try {
            Copy-Item -Path $_.FullName -Destination $dest -Force -ErrorAction Stop
            Write-Log "[已复制] 共享知识层\$($_.Name)"
            $copied++
        } catch {
            Write-Log "[失败] 共享知识层\$($_.Name) : $_"
            $failed++
        }
    }
}

# 同步企业材料
if (Test-Path $dSrcCompany) {
    Get-ChildItem -Path $dSrcCompany -File | ForEach-Object {
        $dest = Join-Path $eDstCompany $_.Name
        if (Test-Path $dest) {
            Write-Log "[跳过-已存在] $($_.Name)"
            $skipped++
            return
        }
        try {
            Copy-Item -Path $_.FullName -Destination $dest -Force -ErrorAction Stop
            Write-Log "[已复制] 企业材料\$($_.Name)"
            $copied++
        } catch {
            Write-Log "[失败] 企业材料\$($_.Name) : $_"
            $failed++
        }
    }
}

Write-Log "同步完成: 复制 $copied 个, 跳过 $skipped 个, 失败 $failed 个"
Write-Log "========== 结束 =========="