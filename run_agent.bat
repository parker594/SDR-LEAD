@echo off
REM Helper script to run the agent without needing uv on PATH
REM This uses the project's .venv created by uv sync

cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found!
    echo Please run: uv sync
    echo Or manually: python -m venv .venv ^&^& .venv\Scripts\pip install "livekit-agents[silero,turn-detector]~=1.3" livekit-plugins-noise-cancellation~=0.2 python-dotenv
    exit /b 1
)

REM Run the agent script with the venv python
.venv\Scripts\python.exe src\agent.py %*
