@echo off
chcp 65001 >nul
echo ========================================
echo  Obsidian 链接修复脚本
echo ========================================
echo.

set "basePath=E:\Obsidian\高新、研发费用加计扣除仓\00 总索引\桥接主题"

echo [步骤1] 更新4个桥接主题文件的时间戳...
powershell -Command "$files = @('外聘研发人员','研发费用加计扣除','社保公积金链','研发证据链'); foreach ($name in $files) { $path = '%basePath%\' + $name + '.md'; if (Test-Path $path) { (Get-Item $path).LastWriteTime = Get-Date; Write-Host '  ✅ 已更新: ' $name } else { Write-Host '  ❌ 不存在: ' $name } }"

echo.
echo [步骤2] 请手动执行以下操作：
echo   1. 完全关闭 Obsidian（不是Reload，是退出）
echo   2. 删除文件：E:\Obsidian\高新、研发费用加计扣除仓\.obsidian\workspace.json
echo   3. 重新打开 Obsidian
echo   4. 等待 Obsidian 完成索引（底部状态栏会显示进度）
echo.
echo 说明：workspace.json 存储了 Obsidian 的工作区缓存，
echo       删除后会强制重建链接索引，不会丢失任何笔记内容。
echo.
pause
