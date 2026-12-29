@echo off
cd /d "%~dp0"
set PYTHONUTF8=1
python -B server.py --open
if errorlevel 1 pause
