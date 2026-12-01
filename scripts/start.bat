@echo off
setlocal
cd /d "%~dp0\.."

echo Starting LOCAL BRAIN AI (100%% Offline)...

if not exist "venv\Scripts\python.exe" (
    echo ERROR: Virtual environment not found. Run scripts\setup_windows.bat first.
    pause
    exit /b 1
)

echo Checking local Ollama service...
powershell -NoProfile -Command "try { Invoke-WebRequest -Uri 'http://127.0.0.1:11434/api/tags' -UseBasicParsing -TimeoutSec 2 | Out-Null; exit 0 } catch { exit 1 }"
if errorlevel 1 (
    echo WARNING: Ollama service is not responding on http://127.0.0.1:11434.
    echo If Ollama is installed, start it before asking questions.
)

echo Starting Local Brain AI Backend on http://127.0.0.1:8000 ...
start "LocalBrainAI-Backend" cmd /k "cd /d %cd% && venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000"

timeout /t 3 /nobreak >nul

echo Opening Local Brain AI in your browser...
start "" "http://127.0.0.1:8000"

echo Local Brain AI is running! Use scripts\stop.bat to stop.
