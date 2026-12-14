@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>&1
if errorlevel 1 goto python
py -3 -B -m tools.dashboard --open
goto end
:python
python -B -m tools.dashboard --open
:end
if errorlevel 1 pause
