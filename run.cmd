@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Python environment not found. Run these commands first:
    echo py -3.12 -m venv .venv
    echo .venv\Scripts\python.exe -m pip install -e ".[dev]"
    exit /b 1
)
if "%~1"=="" (
    ".venv\Scripts\python.exe" -m bc02.cli dashboard
) else (
    ".venv\Scripts\python.exe" -m bc02.cli %*
)
exit /b %errorlevel%
