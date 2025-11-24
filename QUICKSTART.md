# Quick Start Guide (Without UV)

This guide shows how to run the agent using standard Python commands without needing the `uv` tool.

## Prerequisites
- Python 3.9 or higher
- Git (to clone the repo)

## Setup Steps

### 1. Install Dependencies

From the project root directory:

```cmd
python -m pip install "livekit-agents[silero,turn-detector]~=1.3" livekit-plugins-noise-cancellation~=0.2 python-dotenv pytest pytest-asyncio
```

Or if you want to use the project's `.venv` (recommended):

```cmd
cd agent-starter-python
python -m venv .venv
.venv\Scripts\activate
python -m pip install "livekit-agents[silero,turn-detector]~=1.3" livekit-plugins-noise-cancellation~=0.2 python-dotenv pytest pytest-asyncio
```

### 2. Configure Environment Variables

Copy `.env.example` to `.env.local` and fill in your LiveKit credentials:

```cmd
copy .env.example .env.local
```

Edit `.env.local` and add:
- `LIVEKIT_URL` - Your LiveKit server URL
- `LIVEKIT_API_KEY` - Your API key
- `LIVEKIT_API_SECRET` - Your API secret

You can get these from [LiveKit Cloud](https://cloud.livekit.io/) or use the LiveKit CLI:

```cmd
lk cloud auth
lk app env -w -d .env.local
```

### 3. Download Required Models

```cmd
run_agent.bat download-files
```

Or without the helper script:
```cmd
.venv\Scripts\python.exe src\agent.py download-files
```

### 4. Run the Agent

**Console Mode (interactive):**
```cmd
run_agent.bat console
```

**Dev Mode (for frontend/telephony):**
```cmd
run_agent.bat dev
```

**Production Mode:**
```cmd
run_agent.bat start
```

**Run Tests:**
```cmd
run_tests.bat
```

## Helper Scripts Created

- `run_agent.bat` - Wrapper to run agent commands without needing `uv`
- `run_tests.bat` - Wrapper to run pytest

## Troubleshooting

### "ws_url is required" Error
You need to set up your `.env.local` file with LiveKit credentials. See step 2 above.

### "ModuleNotFoundError: No module named 'livekit.agents'"
Dependencies aren't installed. Run the pip install command from step 1.

### Models not downloading
Make sure you have an internet connection and run:
```cmd
run_agent.bat download-files
```

## Alternative: Using UV (Recommended)

If you want to use the `uv` tool as shown in the main README:

1. Install UV via pipx:
```cmd
python -m pip install --user pipx
python -m pipx ensurepath
python -m pipx install uv
```

2. Restart your terminal, then run:
```cmd
cd agent-starter-python
uv sync
uv run python src\agent.py download-files
uv run python src\agent.py console
```
