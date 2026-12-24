@echo off
chcp 65001 >nul
echo 正在更新桥接主题文件的时间戳...
echo.

set "basePath=E:\Obsidian\高新、研发费用加计扣除仓\00 总索引\桥接主题"

for %%f in ("外聘研发人员" "研发费用加计扣除" "社保公积金链" "研发证据链") do (
    set "filePath=%basePath%\%%f.md"
    if exist "%basePath%\%%f.md" (
        copy "%basePath%\%%f.md" "%basePath%\%%f.md.bak" >nul 2>&1
        copy "%basePath%\%%f.md.bak" "%basePath%\%%f.md" >nul 2>&1
        del "%basePath%\%%f.md.bak" >nul 2>&1
        echo ✅ 已更新: %%f.md
    ) else (
        echo ❌ 文件不存在: %%f.md
    )
)

echo.
echo 完成！请重新加载 Obsidian：
echo   1. 按 Ctrl+P
echo   2. 输入 Reload app without saving
echo   3. 回车执行
echo.
pause
