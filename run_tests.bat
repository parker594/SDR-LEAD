@echo off
REM Helper script to run pytest without needing uv on PATH
REM This uses the project's .venv created by uv sync

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found!
    echo Please run: uv sync first
    exit /b 1
)

REM Run pytest with the venv python
.venv\Scripts\python.exe -m pytest %*
