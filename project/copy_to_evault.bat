@echo off
chcp 65001 >nul
echo ============================================
echo  D盘每日追加文件 → E盘Obsidian仓 同步脚本
echo ============================================
echo.

set D_SRC=D:\桌面文件\2026赢科\每日追加文件\共享知识层
set E_DST=E:\Obsidian\高新、研发费用加计扣除仓\2026赢科\每日追加文件\共享知识层

set COPIED=0
set SKIPPED=0
set FAILED=0

echo [共享知识层] 开始同步...
echo.

REM 跳过以下4个重复文件（E盘已有加日期前缀/【重要】后缀的版本）
REM 1. 研发活动认定标准与加计扣除合规指引.md → 2026.08.06研发活动认定标准与加计扣除合规指引【重要】.md
REM 2. 赢科研发项目不相符内容与认定标准对照清单.md → 2026.08.06赢科研发项目不相符内容与认定标准对照清单【重要】.md
REM 3. 赢科研发项目技术创新成果报告_税务稽查审查意见.md → 2026.08.07赢科研发项目技术创新成果报告_税务稽查审查意见.md
REM 4. 赢科研发项目技术创新成果报告_V3审查与修改前后风险评估.md → 2026.08.07赢科研发项目技术创新成果报告_V3审查与修改前后风险评估.md

for %%f in ("%D_SRC%\*") do (
    set "fname=%%~nxf"
    setlocal enabledelayedexpansion
    if "!fname!"=="赢科研发项目技术创新成果报告_V3审查与修改前后风险评估.md" (
        echo   [跳过-重复] !fname!
        set /a SKIPPED+=1
    ) else if "!fname!"=="赢科研发项目技术创新成果报告_税务稽查审查意见.md" (
        echo   [跳过-重复] !fname!
        set /a SKIPPED+=1
    ) else if "!fname!"=="赢科研发项目不相符内容与认定标准对照清单.md" (
        echo   [跳过-重复] !fname!
        set /a SKIPPED+=1
    ) else if "!fname!"=="研发活动认定标准与加计扣除合规指引.md" (
        echo   [跳过-重复] !fname!
        set /a SKIPPED+=1
    ) else (
        if exist "%E_DST%\!fname!" (
            echo   [跳过-已存在] !fname!
            set /a SKIPPED+=1
        ) else (
            copy "%%f" "%E_DST%\" >nul 2>&1
            if !errorlevel!==0 (
                echo   [已复制] !fname!
                set /a COPIED+=1
            ) else (
                echo   [失败] !fname!
                set /a FAILED+=1
            )
        )
    )
    endlocal
)

echo.
echo ============================================
echo  共享知识层: 复制 %COPIED% 个, 跳过 %SKIPPED% 个, 失败 %FAILED% 个
echo ============================================
echo.
echo 同步完成！按任意键退出...
pause >nul