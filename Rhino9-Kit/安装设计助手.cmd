@echo off
chcp 65001 >nul
echo 将安装或升级当前用户的产品改款 Skill，已有版本会先备份。
powershell.exe -NoProfile -File "%~dp0install.ps1"
if errorlevel 1 echo 安装未完成，请保留提示信息，参考使用说明。
pause
