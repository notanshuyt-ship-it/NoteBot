@echo off
cd /d "%~dp0\.."
echo ============================================
echo   LOCAL BRAIN AI - System Inspection
echo ============================================
venv\Scripts\python.exe -c "import json; from backend.core.local_model_manager import get_hardware_report; print(json.dumps(get_hardware_report(), indent=2))"
pause
