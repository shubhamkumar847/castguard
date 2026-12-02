@echo off
setlocal EnableExtensions
cd /d "%~dp0"

echo ========================================================================
echo   CASTGUARD Safe Backend Shutdown
echo ========================================================================
echo.

powershell -NoProfile -Command "$targets = @(Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.Name -like 'python*' -and $_.CommandLine -like '*uvicorn*' -and $_.CommandLine -like '*backend.app.main:app*' }); if ($targets.Count -eq 0) { Write-Host '[INFO] No running CASTGUARD Uvicorn process (backend.app.main:app) was found.'; $other = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue; if ($other) { foreach ($c in $other) { $op = Get-CimInstance Win32_Process -Filter ('ProcessId=' + $c.OwningProcess) -ErrorAction SilentlyContinue; $oname = if ($op) { $op.Name } else { 'unknown' }; Write-Host ('[NOTE] Port 8000 is held by non-matching process ' + $oname + ' (PID ' + $c.OwningProcess + '); left untouched.') } }; exit 0 }; $ids = @($targets | ForEach-Object { $_.ProcessId }); $roots = @($targets | Where-Object { $ids -notcontains $_.ParentProcessId }); $rc = 0; foreach ($t in $roots) { Write-Host ('Stopping CASTGUARD Uvicorn tree root PID ' + $t.ProcessId + ' ...'); cmd /c ('taskkill /PID ' + $t.ProcessId + ' /T /F') | Out-Host; if ($LASTEXITCODE -ne 0) { $rc = 1 } }; if ($rc -eq 0) { Write-Host '[OK] CASTGUARD backend process tree stopped cleanly.' } else { Write-Host '[WARN] One or more CASTGUARD processes could not be stopped.' }; exit $rc"
set "STOP_RC=%ERRORLEVEL%"
exit /b %STOP_RC%
