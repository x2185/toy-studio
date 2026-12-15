@echo off
chcp 65001 >nul
echo 先在 Rhino 9 输入 MCPConnect，按提示选择官方 rhino-mcp-router.exe。取消选择不会更改配置。
powershell.exe -NoProfile -STA -File "%~dp0connect.ps1"
if errorlevel 1 echo 未确认连接配置，请参考包内说明。
pause
