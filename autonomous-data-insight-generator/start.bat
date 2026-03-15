@echo off
echo ============================================
echo  ADIG — Starting API + Frontend
echo ============================================

:: ── API server ────────────────────────────────
echo [1/2] Starting Flask API on http://localhost:5000
start "ADIG API" cmd /k "cd /d %~dp0 && pip install -r api\requirements.txt -q && python api\server.py"

:: wait a moment for Flask to boot
timeout /t 3 /nobreak >nul

:: ── Frontend dev server ───────────────────────
echo [2/2] Starting React frontend on http://localhost:3000
start "ADIG Frontend" cmd /k "cd /d %~dp0\frontend && npm install && npm run dev"

echo.
echo  API:      http://localhost:5000/api/health
echo  Frontend: http://localhost:3000
echo.
echo  Both servers are running in separate windows.
echo  Close those windows to stop them.
