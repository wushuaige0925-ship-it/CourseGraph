@echo off
setlocal
cd /d "%~dp0"
set PYTHONUTF8=1
echo CourseGraph - optional local model setup for Windows x64
echo This downloads the Node runtime packages and Qwen3-1.7B-Q8_0 (1.83 GB).
where.exe python >nul 2>&1 || goto missing
where.exe node >nul 2>&1 || goto missing
where.exe npm.cmd >nul 2>&1 || goto missing
where.exe curl.exe >nul 2>&1 || goto missing
call npm.cmd ci --prefix runtime --ignore-scripts --omit=optional --no-audit --no-fund
if errorlevel 1 goto failed
python -B download_model.py
if errorlevel 1 goto failed
python -B check_model.py
if errorlevel 1 goto failed
echo Model ready. Open start.cmd to ask a question.
pause
exit /b 0
:missing
echo This installer requires Python, Node.js with npm, and curl.exe.
:failed
echo Setup did not finish. Review the error above. You can still run start.cmd in extract mode.
pause
exit /b 1
