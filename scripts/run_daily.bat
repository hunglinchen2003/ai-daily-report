@echo off
chcp 65001 >nul
setlocal
set PYTHONIOENCODING=utf-8

cd /d "%~dp0.."

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] 找不到虛擬環境 .venv\Scripts\python.exe，請先建立並安裝套件。
    exit /b 1
)

".venv\Scripts\python.exe" run_daily.py %*
exit /b %ERRORLEVEL%
