@echo off
REM ============================================================
REM  OpsLens AI — Setup & Run Script (Windows)
REM ============================================================

echo.
echo   ===========================================
echo     OpsLens AI  v2  --  Setup ^& Run
echo   ===========================================
echo.

REM ── Check Python ─────────────────────────────────────────────
python --version >nul 2>&1
IF ERRORLEVEL 1 (
  echo [ERROR] Python not found. Install from https://python.org
  pause & exit /b 1
)
echo [OK] Python found

REM ── Check Node ───────────────────────────────────────────────
node --version >nul 2>&1
IF ERRORLEVEL 1 (
  echo [ERROR] Node.js not found. Install from https://nodejs.org
  pause & exit /b 1
)
echo [OK] Node.js found

REM ── .env setup ───────────────────────────────────────────────
IF NOT EXIST "backend\.env" (
  copy "backend\.env.example" "backend\.env" >nul
  echo [INFO] Created backend\.env from .env.example
)

REM Check if key is set
findstr /C:"gsk_your_key_here" "backend\.env" >nul 2>&1
IF NOT ERRORLEVEL 1 (
  echo.
  echo   +-------------------------------------------------+
  echo   ^|  GROQ API KEY REQUIRED                         ^|
  echo   ^|  Get a free key at: console.groq.com           ^|
  echo   +-------------------------------------------------+
  echo.
  set /p GROQ_KEY="  Paste your Groq API key (gsk_...): "
  powershell -Command "(Get-Content backend\.env) -replace '^GROQ_API_KEY=.*', 'GROQ_API_KEY=%GROQ_KEY%' | Set-Content backend\.env"
  echo [OK] Groq API key saved to backend\.env
) ELSE (
  echo [OK] Groq API key already set
)

REM ── Backend virtualenv ───────────────────────────────────────
IF NOT EXIST "backend\venv" (
  echo.
  echo [SETUP] Creating Python virtual environment...
  python -m venv backend\venv
)
echo [OK] Virtual environment ready

REM ── Install Python deps ──────────────────────────────────────
echo.
echo [SETUP] Installing Python dependencies...
backend\venv\Scripts\pip install --quiet --upgrade pip
backend\venv\Scripts\pip install --quiet -r backend\requirements.txt
echo [OK] Python dependencies installed

REM ── Install Node deps ────────────────────────────────────────
echo.
echo [SETUP] Installing frontend dependencies...
cd frontend
call npm install --silent
cd ..
echo [OK] Frontend dependencies installed

REM ── Launch ───────────────────────────────────────────────────
echo.
echo   Backend  --^>  http://localhost:8000
echo   Frontend --^>  http://localhost:5173
echo   API Docs --^>  http://localhost:8000/docs
echo.
echo   Starting both servers in separate windows...
echo   Close those windows to stop.
echo.

REM Start backend in new window
start "OpsLens Backend" cmd /k "cd backend && ..\backend\venv\Scripts\uvicorn main:app --host 0.0.0.0 --port 8000 --reload"

REM Give backend 3 seconds
timeout /t 3 /nobreak >nul

REM Start frontend in new window
start "OpsLens Frontend" cmd /k "cd frontend && npm run dev"

REM Open browser
timeout /t 4 /nobreak >nul
start http://localhost:5173

echo [OK] Both servers launched. Check the new terminal windows.
pause
