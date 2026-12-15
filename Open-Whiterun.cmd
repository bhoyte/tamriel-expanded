@echo off
powershell.exe -NoProfile -File "%~dp0tools\open_whiterun.ps1" %*
if errorlevel 1 pause
