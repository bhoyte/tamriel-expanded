@echo off
setlocal
cd /d "%~dp0" || exit /b 1
python gate-study\connect_repo.py
pause
