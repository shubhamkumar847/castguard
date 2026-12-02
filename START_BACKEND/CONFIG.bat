@echo off
rem ========================================================================
rem CASTGUARD Backend Starter - Central Configuration
rem Safe local defaults only. Do NOT store API keys, tokens, or secrets here.
rem ========================================================================

pushd "%~dp0.." >nul
if not defined CASTGUARD_PROJECT_ROOT set "CASTGUARD_PROJECT_ROOT=%CD%"
popd >nul

pushd "%~dp0" >nul
if not defined CASTGUARD_LAUNCHER_DIR set "CASTGUARD_LAUNCHER_DIR=%CD%"
popd >nul

if not defined CASTGUARD_VENV_DIR set "CASTGUARD_VENV_DIR=%CASTGUARD_PROJECT_ROOT%\.venv"
if not defined CASTGUARD_PYTHON_EXE set "CASTGUARD_PYTHON_EXE=%CASTGUARD_VENV_DIR%\Scripts\python.exe"
if not defined CASTGUARD_ACTIVATE_BAT set "CASTGUARD_ACTIVATE_BAT=%CASTGUARD_VENV_DIR%\Scripts\activate.bat"

rem Verified FastAPI ASGI entrypoint
if not defined CASTGUARD_APP_IMPORT set "CASTGUARD_APP_IMPORT=backend.app.main:app"

rem Keep strictly bound to loopback 127.0.0.1 for local workstation safety
if not defined CASTGUARD_HOST set "CASTGUARD_HOST=127.0.0.1"
if not defined CASTGUARD_PORT set "CASTGUARD_PORT=8000"
if not defined CASTGUARD_ALT_PORT set "CASTGUARD_ALT_PORT=8001"
if not defined CASTGUARD_USE_ALT_PORT_ON_CONFLICT set "CASTGUARD_USE_ALT_PORT_ON_CONFLICT=0"

rem Reload mode (1=enabled for local development, 0=disabled)
if not defined CASTGUARD_RELOAD set "CASTGUARD_RELOAD=1"

rem Readiness & browser controls
if not defined CASTGUARD_STARTUP_TIMEOUT_SEC set "CASTGUARD_STARTUP_TIMEOUT_SEC=30"
if not defined CASTGUARD_HEALTH_PATH set "CASTGUARD_HEALTH_PATH=/api/v1/health"
if not defined CASTGUARD_READINESS_PATH set "CASTGUARD_READINESS_PATH=/api/v1/reliability/readiness"
if not defined CASTGUARD_AUTO_OPEN_BROWSER set "CASTGUARD_AUTO_OPEN_BROWSER=1"

rem Logging and launcher-owned PID tracking
if not defined CASTGUARD_LOG_DIR set "CASTGUARD_LOG_DIR=%CASTGUARD_LAUNCHER_DIR%\logs"
if not defined CASTGUARD_PID_FILE set "CASTGUARD_PID_FILE=%CASTGUARD_LOG_DIR%\castguard_backend.pid"

rem Keep CMD window visible on errors / reuse (set 0 only for non-interactive CI tests)
if not defined CASTGUARD_INTERACTIVE_PAUSE set "CASTGUARD_INTERACTIVE_PAUSE=1"
