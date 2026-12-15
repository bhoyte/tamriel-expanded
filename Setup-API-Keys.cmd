@echo off
setlocal
python "%~dp0gate-study\local_keys.py"
if errorlevel 1 pause
