@echo off
echo Stopping Local Brain AI processes...
taskkill /FI "WINDOWTITLE eq LocalBrainAI-Backend*" /T /F >nul 2>&1
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000" ^| findstr "LISTENING"') do (
    taskkill /PID %%a /F >nul 2>&1
)
echo Local Brain AI stopped.
pause
