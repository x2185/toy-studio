@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>&1
if errorlevel 1 goto python
py -3 -I -B tools\team.py
goto end
:python
python -I -B tools\team.py
:end
pause
