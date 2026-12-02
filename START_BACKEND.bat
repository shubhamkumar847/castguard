@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ========================================================================
echo   CASTGUARD Local Backend Startup (Host: 127.0.0.1  Port: 8000)
echo ========================================================================
echo.

if not exist "%~dp0.venv\Scripts\python.exe" (
    echo [ERROR] Project virtual environment not found at:
    echo         "%~dp0.venv\Scripts\python.exe"
    echo Create it first using Python 3.11 and install requirements.txt.
    goto :fail
)

if exist "%~dp0.venv\Scripts\activate.bat" (
    call "%~dp0.venv\Scripts\activate.bat"
) else (
    echo [ERROR] Missing activation script: "%~dp0.venv\Scripts\activate.bat"
    goto :fail
)

echo [1/4] Checking Python runtime and dependency integrity (pip check)...
"%~dp0.venv\Scripts\python.exe" --version
"%~dp0.venv\Scripts\python.exe" -m pip check
if errorlevel 1 (
    echo.
    echo [ERROR] Dependency check failed ^(python -m pip check^).
    goto :fail
)

echo [2/4] Verifying core FastAPI/Uvicorn imports...
"%~dp0.venv\Scripts\python.exe" -c "import fastapi, uvicorn, pydantic; from backend.app.main import app; print('Verified app:', app.title, app.version)"
if errorlevel 1 (
    echo.
    echo [ERROR] Failed to import CASTGUARD FastAPI application ^(backend.app.main:app^).
    goto :fail
)

echo [3/4] Checking TCP port 8000 availability...
powershell -NoProfile -Command "$conns = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue; if ($conns) { foreach ($c in $conns) { $p = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $c.OwningProcess) -ErrorAction SilentlyContinue; if ($p -and $p.CommandLine -like '*backend.app.main:app*') { Write-Host ('[INFO] CASTGUARD backend is already running (PID ' + $c.OwningProcess + ').'); exit 10 } else { $pname = if ($p) { $p.Name } else { 'unknown' }; Write-Host ('[CONFLICT] Port 8000 is occupied by unrelated process ' + $pname + ' (PID ' + $c.OwningProcess + ').'); Write-Host 'Will NOT terminate unrelated processes. Run Uvicorn manually with --port 8001 if needed.'; exit 20 } } } else { exit 0 }"
set "PORT_STATUS=%ERRORLEVEL%"

if "%PORT_STATUS%"=="10" (
    echo.
    echo Local URLs for existing CASTGUARD instance:
    echo   Backend API : http://127.0.0.1:8000
    echo   Swagger UI  : http://127.0.0.1:8000/docs
    echo   ReDoc       : http://127.0.0.1:8000/redoc
    echo   OpenAPI JSON: http://127.0.0.1:8000/openapi.json
    echo   Health      : http://127.0.0.1:8000/api/v1/health
    echo   Readiness   : http://127.0.0.1:8000/api/v1/reliability/readiness
    echo.
    pause
    exit /b 0
)

if "%PORT_STATUS%"=="20" (
    echo.
    goto :fail
)

echo [4/4] Starting Uvicorn on http://127.0.0.1:8000 ...
echo.
echo Local URLs:
echo   Backend API : http://127.0.0.1:8000
echo   Swagger UI  : http://127.0.0.1:8000/docs
echo   ReDoc       : http://127.0.0.1:8000/redoc
echo   OpenAPI JSON: http://127.0.0.1:8000/openapi.json
echo   Health      : http://127.0.0.1:8000/api/v1/health
echo   Readiness   : http://127.0.0.1:8000/api/v1/reliability/readiness
echo   Contract    : http://127.0.0.1:8000/api/v1/metadata/contract
echo.
echo Press CTRL+C in this window or run STOP_BACKEND.bat to stop the server.
echo ========================================================================
echo.

"%~dp0.venv\Scripts\python.exe" -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
set "UVICORN_RC=%ERRORLEVEL%"
echo.
echo CASTGUARD backend exited with code %UVICORN_RC%.
pause
exit /b %UVICORN_RC%

:fail
echo.
echo Startup aborted. Review the diagnostics above.
pause
exit /b 1
