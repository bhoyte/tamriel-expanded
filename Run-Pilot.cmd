@echo off
setlocal
cd /d "%~dp0gate-study" || exit /b 1
echo Checking providers and GitHub. No generation until you confirm each service.
python pilot.py --live
pause
