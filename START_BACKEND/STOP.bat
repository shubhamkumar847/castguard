@echo off
setlocal EnableExtensions
call "%~dp0CONFIG.bat"
cd /d "%CASTGUARD_PROJECT_ROOT%"

if not exist "%CASTGUARD_LOG_DIR%" mkdir "%CASTGUARD_LOG_DIR%" >nul 2>&1
for /f "usebackq delims=" %%T in (`powershell -NoProfile -Command "Get-Date -Format 'yyyyMMdd_HHmmss'"`) do set "STOP_TS=%%T"
if not defined STOP_TS set "STOP_TS=manual"
set "SHUTDOWN_LOG=%CASTGUARD_LOG_DIR%\shutdown_%STOP_TS%.log"

echo ========================================================================
echo   CASTGUARD Backend Safe Shutdown
echo ========================================================================
echo.
> "%SHUTDOWN_LOG%" echo [%DATE% %TIME%] Shutdown requested. PID file: %CASTGUARD_PID_FILE%

if not exist "%CASTGUARD_PID_FILE%" (
    echo [INFO] CASTGUARD backend does not appear to be running ^(no active PID file found^).
    echo        Checked: "%CASTGUARD_PID_FILE%"
    >> "%SHUTDOWN_LOG%" echo [INFO] No PID file present; unrelated Python/port processes left untouched.
    goto :done_clean
)

powershell -NoProfile -Command ^
    "$pidPath = '%CASTGUARD_PID_FILE%';" ^
    "$appImp = '%CASTGUARD_APP_IMPORT%';" ^
    "$logPath = '%SHUTDOWN_LOG%';" ^
    "try { $meta = Get-Content -LiteralPath $pidPath -Raw | ConvertFrom-Json } catch { Write-Host '[ERROR] Corrupt PID file; refusing blind termination.'; Add-Content $logPath '[ERROR] Corrupt PID JSON'; exit 1 };" ^
    "$trackedPid = [int]$meta.pid;" ^
    "$proc = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $trackedPid) -ErrorAction SilentlyContinue;" ^
    "if (-not $proc) {" ^
    "  Write-Host ('[INFO] Tracked PID ' + $trackedPid + ' is already stopped. Cleaning stale PID file...');" ^
    "  Remove-Item -LiteralPath $pidPath -Force -ErrorAction SilentlyContinue;" ^
    "  Add-Content $logPath ('[INFO] Stale PID ' + $trackedPid + ' cleaned up.');" ^
    "  exit 0" ^
    "};" ^
    "$cmdLine = [string]$proc.CommandLine;" ^
    "$matchesIdentity = ($proc.Name -like 'python*') -and ($cmdLine -like '*uvicorn*') -and ($cmdLine -like ('*' + $appImp + '*'));" ^
    "if (-not $matchesIdentity) {" ^
    "  Write-Host ('[SAFEGUARD] PID ' + $trackedPid + ' (' + $proc.Name + ') does NOT match CASTGUARD Uvicorn (' + $appImp + '). Refusing to terminate unrelated process.');" ^
    "  Add-Content $logPath ('[SAFEGUARD] PID identity mismatch: ' + $proc.Name);" ^
    "  exit 2" ^
    "};" ^
    "Write-Host ('Stopping verified CASTGUARD backend PID ' + $trackedPid + ' (port ' + $meta.port + ') ...');" ^
    "cmd /c ('taskkill /PID ' + $trackedPid + ' /T /F') | Out-Host;" ^
    "if ($LASTEXITCODE -ne 0) { Write-Host '[ERROR] Failed terminating CASTGUARD process tree.'; Add-Content $logPath '[ERROR] taskkill failed'; exit 1 };" ^
    "Remove-Item -LiteralPath $pidPath -Force -ErrorAction SilentlyContinue;" ^
    "Write-Host '[OK] CASTGUARD backend stopped and launcher PID file cleaned up.';" ^
    "Add-Content $logPath ('[OK] Terminated PID ' + $trackedPid + ' tree and removed PID file.');" ^
    "exit 0"

set "STOP_RC=%ERRORLEVEL%"
if not "%STOP_RC%"=="0" (
    if "%CASTGUARD_INTERACTIVE_PAUSE%"=="1" pause
    exit /b %STOP_RC%
)

:done_clean
if "%CASTGUARD_INTERACTIVE_PAUSE%"=="1" pause
exit /b 0
