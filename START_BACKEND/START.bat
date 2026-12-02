@echo off
setlocal EnableExtensions
call "%~dp0CONFIG.bat"
cd /d "%CASTGUARD_PROJECT_ROOT%"

if not exist "%CASTGUARD_LOG_DIR%" mkdir "%CASTGUARD_LOG_DIR%" >nul 2>&1
for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "Get-Date -Format 'yyyyMMdd_HHmmss'"`) do set "RUN_TS=%%T"
if not defined RUN_TS set "RUN_TS=manual"

set "CASTGUARD_LAUNCHER_LOG=%CASTGUARD_LOG_DIR%\launcher_%RUN_TS%.log"
set "CASTGUARD_SERVER_LOG=%CASTGUARD_LOG_DIR%\uvicorn_%RUN_TS%.log"

echo ========================================================================
echo   CASTGUARD One-Click Backend Launcher
echo   Project Root : %CASTGUARD_PROJECT_ROOT%
echo   Started At   : %DATE% %TIME%
echo ========================================================================
echo.

> "%CASTGUARD_LAUNCHER_LOG%" echo [%DATE% %TIME%] CASTGUARD startup initialized.
>> "%CASTGUARD_LAUNCHER_LOG%" echo [%DATE% %TIME%] Project Root: %CASTGUARD_PROJECT_ROOT%
>> "%CASTGUARD_LAUNCHER_LOG%" echo [%DATE% %TIME%] Configured Venv: %CASTGUARD_VENV_DIR%
>> "%CASTGUARD_LAUNCHER_LOG%" echo [%DATE% %TIME%] Configured App: %CASTGUARD_APP_IMPORT% on %CASTGUARD_HOST%:%CASTGUARD_PORT%

echo [1/4] Verifying Python installation and virtual environment...
where python >nul 2>&1
if errorlevel 1 (
    echo [WARN] No system Python found on PATH; checking project .venv directly...
    >> "%CASTGUARD_LAUNCHER_LOG%" echo [WARN] No system Python on PATH.
)

if not exist "%CASTGUARD_VENV_DIR%" goto :err_no_venv
if not exist "%CASTGUARD_PYTHON_EXE%" goto :err_no_py
if not exist "%CASTGUARD_ACTIVATE_BAT%" goto :err_no_act

call "%CASTGUARD_ACTIVATE_BAT%"
if errorlevel 1 goto :err_act_fail

"%CASTGUARD_PYTHON_EXE%" -c "import pathlib, sys; sys.exit(0 if pathlib.Path(sys.prefix).resolve() == pathlib.Path(r'%CASTGUARD_VENV_DIR%').resolve() else 1)" >> "%CASTGUARD_LAUNCHER_LOG%" 2>&1
if errorlevel 1 goto :err_prefix_mismatch

"%CASTGUARD_PYTHON_EXE%" --version >> "%CASTGUARD_LAUNCHER_LOG%" 2>&1
"%CASTGUARD_PYTHON_EXE%" -c "import fastapi, uvicorn, pydantic; print('Imports OK:', 'fastapi=' + fastapi.__version__, 'uvicorn=' + uvicorn.__version__)" >> "%CASTGUARD_LAUNCHER_LOG%" 2>&1
if errorlevel 1 goto :err_missing_pkgs

echo [2/4] Running dependency integrity check ^(python -m pip check^)...
"%CASTGUARD_PYTHON_EXE%" -m pip check >> "%CASTGUARD_LAUNCHER_LOG%" 2>&1
if errorlevel 1 goto :err_pip_check

echo [3/4] Running cold FastAPI import and OpenAPI check ^(%CASTGUARD_APP_IMPORT%^)...
"%CASTGUARD_PYTHON_EXE%" -c "import importlib, os; mod_name, attr = os.environ['CASTGUARD_APP_IMPORT'].split(':', 1); app_obj = getattr(importlib.import_module(mod_name), attr); spec = app_obj.openapi(); print('Cold OpenAPI OK:', spec['info']['title'], spec['info']['version'], 'paths=' + str(len(spec['paths'])))" >> "%CASTGUARD_LAUNCHER_LOG%" 2>&1
if errorlevel 1 goto :err_app_import

echo [4/4] Checking port %CASTGUARD_PORT% availability...
powershell -NoProfile -Command "$port=[int]'%CASTGUARD_PORT%'; $appImp='%CASTGUARD_APP_IMPORT%'; $conns=@(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue); if($conns.Count -eq 0){ exit 0 }; foreach($c in $conns){ $p=Get-CimInstance Win32_Process -Filter ('ProcessId='+$c.OwningProcess) -ErrorAction SilentlyContinue; if($p -and $p.CommandLine -like '*uvicorn*' -and $p.CommandLine -like ('*'+$appImp+'*')){ Write-Host ('[INFO] Existing CASTGUARD backend detected on port ' + $port + ' (PID ' + $c.OwningProcess + ').'); exit 10 } else { $n=if($p){$p.Name}else{'unknown'}; Write-Host ('[CONFLICT] Port ' + $port + ' is occupied by unrelated process ' + $n + ' (PID ' + $c.OwningProcess + ').'); exit 20 } }" >> "%CASTGUARD_LAUNCHER_LOG%" 2>&1
set "PORT_CHECK_RC=%ERRORLEVEL%"

if "%PORT_CHECK_RC%"=="10" goto :reuse_existing
if "%PORT_CHECK_RC%"=="20" goto :port_conflict

:launch_backend
echo [INFO] Launching CASTGUARD backend and waiting for /health on %CASTGUARD_HOST%:%CASTGUARD_PORT%...
"%CASTGUARD_PYTHON_EXE%" -u "%CASTGUARD_LAUNCHER_DIR%\runtime_runner.py"
set "RUNNER_RC=%ERRORLEVEL%"

if not "%RUNNER_RC%"=="0" goto :err_runner_exit

if "%CASTGUARD_INTERACTIVE_PAUSE%"=="1" (
    echo.
    echo CASTGUARD backend stopped cleanly.
    pause
)
exit /b 0

:reuse_existing
echo [INFO] Verifying existing CASTGUARD backend health on http://%CASTGUARD_HOST%:%CASTGUARD_PORT%%CASTGUARD_HEALTH_PATH% ...
"%CASTGUARD_PYTHON_EXE%" -c "import os, sys, httpx; base=f'http://{os.environ[\"CASTGUARD_HOST\"]}:{os.environ[\"CASTGUARD_PORT\"]}'; h=httpx.Client(trust_env=False,timeout=3.0).get(base+os.environ['CASTGUARD_HEALTH_PATH']); sys.exit(0 if h.status_code==200 and h.json().get('status')=='healthy' else 1)" >> "%CASTGUARD_LAUNCHER_LOG%" 2>&1
if errorlevel 1 goto :err_existing_unhealthy

echo.
echo =========================================
echo           CASTGUARD BACKEND
echo =========================================
echo.
echo [OK] Python Environment
echo [OK] Virtual Environment
echo [OK] Dependency Check
echo [OK] Application Import
echo [OK] Existing CASTGUARD Instance Reused
echo [OK] Backend Health Check
echo.
echo BACKEND STATUS: RUNNING ^(REUSED EXISTING^)
echo.
echo LOCAL API  : http://%CASTGUARD_HOST%:%CASTGUARD_PORT%
echo SWAGGER UI : http://%CASTGUARD_HOST%:%CASTGUARD_PORT%/docs
echo REDOC      : http://%CASTGUARD_HOST%:%CASTGUARD_PORT%/redoc
echo OPENAPI    : http://%CASTGUARD_HOST%:%CASTGUARD_PORT%/openapi.json
echo =========================================
>> "%CASTGUARD_LAUNCHER_LOG%" echo [OK] Healthy existing instance verified and reused on port %CASTGUARD_PORT%.

if "%CASTGUARD_AUTO_OPEN_BROWSER%"=="1" (
    "%CASTGUARD_PYTHON_EXE%" -c "import os, time, webbrowser; b=f'http://{os.environ[\"CASTGUARD_HOST\"]}:{os.environ[\"CASTGUARD_PORT\"]}'; [webbrowser.open_new_tab(b+p) or time.sleep(0.2) for p in ('/docs','/redoc','/openapi.json')]"
)
if "%CASTGUARD_INTERACTIVE_PAUSE%"=="1" (
    echo.
    pause
)
exit /b 0

:port_conflict
powershell -NoProfile -Command "$port=[int]'%CASTGUARD_PORT%'; $conns=@(Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue); foreach($c in $conns){ $p=Get-CimInstance Win32_Process -Filter ('ProcessId='+$c.OwningProcess) -ErrorAction SilentlyContinue; $n=if($p){$p.Name}else{'unknown'}; Write-Host ('[CONFLICT] Port ' + $port + ' is currently held by ' + $n + ' (PID ' + $c.OwningProcess + ').') }"
if "%CASTGUARD_USE_ALT_PORT_ON_CONFLICT%"=="1" goto :try_alt_port

echo [SAFEGUARD] Unrelated process left untouched ^(never terminates non-CASTGUARD processes^).
echo [OPTION] To use port %CASTGUARD_ALT_PORT% instead, edit CASTGUARD_PORT=%CASTGUARD_ALT_PORT% or set CASTGUARD_USE_ALT_PORT_ON_CONFLICT=1 in CONFIG.bat.
>> "%CASTGUARD_LAUNCHER_LOG%" echo [ERROR] Port %CASTGUARD_PORT% conflict with unrelated process; auto-fallback disabled.
goto :fail

:try_alt_port
echo [INFO] Checking configured alternative port %CASTGUARD_ALT_PORT%...
powershell -NoProfile -Command "$ap=[int]'%CASTGUARD_ALT_PORT%'; $c=@(Get-NetTCPConnection -LocalPort $ap -State Listen -ErrorAction SilentlyContinue); if($c.Count -gt 0){ exit 1 } else { exit 0 }"
if errorlevel 1 goto :err_alt_occupied

set "CASTGUARD_PORT=%CASTGUARD_ALT_PORT%"
echo [OK] Safely switching to configured alternative port %CASTGUARD_PORT%.
>> "%CASTGUARD_LAUNCHER_LOG%" echo [INFO] Switched to configured alternative port %CASTGUARD_PORT%.
goto :launch_backend

:err_no_venv
echo [ERROR] Project virtual environment directory missing:
echo         "%CASTGUARD_VENV_DIR%"
echo [RECOVERY] Create .venv with Python 3.11 and install requirements.txt:
echo            python -m venv "%CASTGUARD_VENV_DIR%"
echo            "%CASTGUARD_VENV_DIR%\Scripts\python.exe" -m pip install -r requirements.txt
>> "%CASTGUARD_LAUNCHER_LOG%" echo [ERROR] Virtual environment directory missing: %CASTGUARD_VENV_DIR%
goto :fail

:err_no_py
echo [ERROR] Python executable missing in virtual environment:
echo         "%CASTGUARD_PYTHON_EXE%"
echo [RECOVERY] Recreate .venv with Python 3.11 and install requirements.txt.
>> "%CASTGUARD_LAUNCHER_LOG%" echo [ERROR] Python executable missing: %CASTGUARD_PYTHON_EXE%
goto :fail

:err_no_act
echo [ERROR] Virtual environment activation script missing:
echo         "%CASTGUARD_ACTIVATE_BAT%"
>> "%CASTGUARD_LAUNCHER_LOG%" echo [ERROR] Activation script missing: %CASTGUARD_ACTIVATE_BAT%
goto :fail

:err_act_fail
echo [ERROR] Failed to activate virtual environment "%CASTGUARD_ACTIVATE_BAT%".
>> "%CASTGUARD_LAUNCHER_LOG%" echo [ERROR] Failed activating .venv.
goto :fail

:err_prefix_mismatch
echo [ERROR] Active Python interpreter does not resolve inside expected .venv "%CASTGUARD_VENV_DIR%".
>> "%CASTGUARD_LAUNCHER_LOG%" echo [ERROR] sys.prefix mismatch against %CASTGUARD_VENV_DIR%
goto :fail

:err_missing_pkgs
echo [ERROR] Required packages ^(fastapi/uvicorn/pydantic^) could not be imported from .venv.
echo [RECOVERY] Run: "%CASTGUARD_PYTHON_EXE%" -m pip install -r requirements.txt
>> "%CASTGUARD_LAUNCHER_LOG%" echo [ERROR] Missing fastapi/uvicorn/pydantic inside .venv.
goto :fail

:err_pip_check
echo [ERROR] Dependency integrity check failed ^(python -m pip check^).
echo         Inspect log: "%CASTGUARD_LAUNCHER_LOG%"
type "%CASTGUARD_LAUNCHER_LOG%"
goto :fail

:err_app_import
echo [ERROR] Cold FastAPI application import or OpenAPI check failed for "%CASTGUARD_APP_IMPORT%".
echo         See diagnostic details below and in "%CASTGUARD_LAUNCHER_LOG%":
echo.
type "%CASTGUARD_LAUNCHER_LOG%"
goto :fail

:err_existing_unhealthy
echo [ERROR] Existing CASTGUARD process on port %CASTGUARD_PORT% failed health check.
echo [RECOVERY] Run STOP.bat first, then re-run START.bat.
>> "%CASTGUARD_LAUNCHER_LOG%" echo [ERROR] Existing CASTGUARD instance unhealthy; refusing duplicate start.
goto :fail

:err_alt_occupied
echo [ERROR] Alternative port %CASTGUARD_ALT_PORT% is also occupied. Stop conflicting service or change CASTGUARD_PORT in CONFIG.bat.
>> "%CASTGUARD_LAUNCHER_LOG%" echo [ERROR] Both %CASTGUARD_PORT% and %CASTGUARD_ALT_PORT% occupied.
goto :fail

:err_runner_exit
echo.
echo [ERROR] CASTGUARD backend exited with failure code %RUNNER_RC%.
goto :fail

:fail
echo.
echo [FAILED] CASTGUARD backend did not start. Log: "%CASTGUARD_LAUNCHER_LOG%"
if "%CASTGUARD_INTERACTIVE_PAUSE%"=="1" pause
exit /b 1
