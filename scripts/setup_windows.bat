@echo off
setlocal
echo ============================================
echo   LOCAL BRAIN AI - Windows Setup
echo ============================================

cd /d "%~dp0\.."

echo [1/6] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python 3.11+ is not installed or not in PATH.
    pause
    exit /b 1
)

echo [2/6] Creating Python virtual environment...
if not exist "venv" (
    python -m venv venv
)

echo [3/6] Installing Python backend dependencies...
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

echo [4/6] Downloading local embedding model for offline use...
python -c "from sentence_transformers import SentenceTransformer; m = SentenceTransformer('BAAI/bge-small-en-v1.5'); m.save('local_models/embeddings/BAAI--bge-small-en-v1.5')"

echo [5/6] Installing and building Frontend...
cd frontend
call npm install
call npm run build
cd ..

echo [6/6] Checking Ollama installation...
where ollama >nul 2>&1
if errorlevel 1 (
    if exist "%LOCALAPPDATA%\Programs\Ollama\ollama.exe" (
        echo Ollama found at %LOCALAPPDATA%\Programs\Ollama\ollama.exe
    ) else (
        echo WARNING: Ollama is not installed.
        echo Download Ollama from https://ollama.com/
        echo After installing, run: ollama pull qwen2.5:3b
    )
) else (
    echo Ollama is installed.
    echo Recommended models for local offline use:
    echo   Lightweight:      ollama pull qwen2.5:1.5b
    echo   Balanced:         ollama pull qwen2.5:3b
    echo   High-performance: ollama pull qwen2.5:7b
)

if not exist ".env" (
    copy .env.example .env >nul
)

echo.
echo Setup complete! Run scripts\start.bat to launch Local Brain AI.
pause
