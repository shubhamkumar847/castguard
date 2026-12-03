@echo off
setlocal EnableExtensions
pushd "%~dp0.." >nul
set "CASTGUARD_PROJECT_ROOT=%CD%"
popd >nul

cd /d "%CASTGUARD_PROJECT_ROOT%"

if not defined CASTGUARD_API_BASE_URL set "CASTGUARD_API_BASE_URL=http://127.0.0.1:8000"
if not defined CASTGUARD_INTERACTIVE_PAUSE set "CASTGUARD_INTERACTIVE_PAUSE=1"

set "VENV_PY=%CASTGUARD_PROJECT_ROOT%\.venv\Scripts\python.exe"
set "VENV_ACT=%CASTGUARD_PROJECT_ROOT%\.venv\Scripts\activate.bat"
set "REPORT_DIR=%CASTGUARD_PROJECT_ROOT%\reports\api_tests"
set "REPORT_FILE=%REPORT_DIR%\latest_api_test_report.md"

if not exist "%REPORT_DIR%" mkdir "%REPORT_DIR%" >nul 2>&1

echo ========================================================================
echo   CASTGUARD Automated Swagger ^& API Test Runner
echo   Project Root : %CASTGUARD_PROJECT_ROOT%
echo   Target API   : %CASTGUARD_API_BASE_URL%
echo ========================================================================
echo.

if not exist "%VENV_PY%" goto :err_no_venv
if not exist "%VENV_ACT%" goto :err_no_venv

call "%VENV_ACT%"
if errorlevel 1 goto :err_act

echo [1/5] Verifying Python and pytest installation...
"%VENV_PY%" --version
if errorlevel 1 goto :err_py
"%VENV_PY%" -m pytest --version
if errorlevel 1 goto :err_pytest

echo [2/5] Running pip integrity check ^(python -m pip check^)...
"%VENV_PY%" -m pip check
if errorlevel 1 goto :err_pip

echo [3/5] Running Mode A - Live HTTP API Suite ^(against %CASTGUARD_API_BASE_URL%^)...
"%VENV_PY%" -c "import os, sys, httpx; r=httpx.Client(trust_env=False,timeout=3.0).get(os.environ['CASTGUARD_API_BASE_URL'].rstrip('/')+'/api/v1/health'); print('Live health HTTP:', r.status_code)" > "%REPORT_DIR%\live_probe.txt" 2>&1
if errorlevel 1 (
    echo [WARN] Live server at %CASTGUARD_API_BASE_URL% is UNAVAILABLE.
    echo        Mode A live tests will fail explicitly without falling back to mocks.
)
"%VENV_PY%" -m pytest tests/api -m live -v --api-base-url="%CASTGUARD_API_BASE_URL%" --junitxml="%REPORT_DIR%\mode_a_live.xml" > "%REPORT_DIR%\mode_a_live.log" 2>&1
set "MODE_A_RC=%ERRORLEVEL%"
type "%REPORT_DIR%\mode_a_live.log"

echo.
echo [4/5] Running Mode B - Isolated TestClient ^& Security Suite...
"%VENV_PY%" -m pytest tests/api -m isolated -v --junitxml="%REPORT_DIR%\mode_b_isolated.xml" > "%REPORT_DIR%\mode_b_isolated.log" 2>&1
set "MODE_B_RC=%ERRORLEVEL%"
type "%REPORT_DIR%\mode_b_isolated.log"

echo.
echo [5/5] Generating combined Markdown report ^(%REPORT_FILE%^)...
"%VENV_PY%" "%CASTGUARD_PROJECT_ROOT%\scripts\generate_api_test_report.py"
set "REPORT_RC=%ERRORLEVEL%"

echo.
echo ========================================================================
echo   API Test Run Summary
echo ========================================================================
echo   Mode A ^(Live HTTP^)     exit code : %MODE_A_RC%  ^(log: reports\api_tests\mode_a_live.log^)
echo   Mode B ^(Isolated^)      exit code : %MODE_B_RC%  ^(log: reports\api_tests\mode_b_isolated.log^)
echo   Report Generator       exit code : %REPORT_RC%  ^(report: reports\api_tests\latest_api_test_report.md^)
echo ========================================================================

if "%CASTGUARD_INTERACTIVE_PAUSE%"=="1" (
    echo.
    pause
)
if not "%MODE_A_RC%"=="0" exit /b %MODE_A_RC%
if not "%MODE_B_RC%"=="0" exit /b %MODE_B_RC%
exit /b %REPORT_RC%

:err_no_venv
echo [ERROR] Project .venv not found at "%VENV_PY%".
if "%CASTGUARD_INTERACTIVE_PAUSE%"=="1" pause
exit /b 1

:err_act
echo [ERROR] Failed to activate "%VENV_ACT%".
if "%CASTGUARD_INTERACTIVE_PAUSE%"=="1" pause
exit /b 1

:err_py
echo [ERROR] Python executable failed.
if "%CASTGUARD_INTERACTIVE_PAUSE%"=="1" pause
exit /b 1

:err_pytest
echo [ERROR] pytest is not installed in .venv.
if "%CASTGUARD_INTERACTIVE_PAUSE%"=="1" pause
exit /b 1

:err_pip
echo [ERROR] python -m pip check failed.
if "%CASTGUARD_INTERACTIVE_PAUSE%"=="1" pause
exit /b 1
