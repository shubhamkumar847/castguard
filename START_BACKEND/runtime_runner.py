"""Supervised Uvicorn runner for CASTGUARD START_BACKEND launcher.

Starts the verified FastAPI application, records the exact launcher-owned PID,
polls the discovered health endpoint before printing the ready dashboard and
opening browser docs, and streams live logs both to CMD and timestamped logs.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import pathlib
import queue
import subprocess
import sys
import threading
import time
import webbrowser

import httpx


def _utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _append_log(path: pathlib.Path, message: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(f"[{_utc_now()}] {message}\n")


def _kill_process_tree(pid: int) -> None:
    subprocess.run(
        ["taskkill", "/PID", str(pid), "/T", "/F"],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )


def _open_url_safely(url: str) -> bool:
    try:
        if webbrowser.open_new_tab(url):
            return True
    except Exception:
        pass
    try:
        os.startfile(url)  # type: ignore[attr-defined]
        return True
    except Exception:
        return False


def main() -> int:
    project_root = pathlib.Path(os.environ["CASTGUARD_PROJECT_ROOT"]).resolve()
    app_import = os.environ["CASTGUARD_APP_IMPORT"]
    host = os.environ["CASTGUARD_HOST"]
    port = int(os.environ["CASTGUARD_PORT"])
    reload_enabled = os.environ.get("CASTGUARD_RELOAD", "1") == "1"
    timeout_sec = float(os.environ.get("CASTGUARD_STARTUP_TIMEOUT_SEC", "30"))
    health_path = os.environ.get("CASTGUARD_HEALTH_PATH", "/api/v1/health")
    readiness_path = os.environ.get("CASTGUARD_READINESS_PATH", "/api/v1/reliability/readiness")
    auto_open = os.environ.get("CASTGUARD_AUTO_OPEN_BROWSER", "1") == "1"
    launcher_log = pathlib.Path(os.environ["CASTGUARD_LAUNCHER_LOG"])
    server_log = pathlib.Path(os.environ["CASTGUARD_SERVER_LOG"])
    pid_file = pathlib.Path(os.environ["CASTGUARD_PID_FILE"])

    base_url = f"http://{host}:{port}"
    docs_url = f"{base_url}/docs"
    redoc_url = f"{base_url}/redoc"
    openapi_url = f"{base_url}/openapi.json"
    health_url = f"{base_url}{health_path}"
    readiness_url = f"{base_url}{readiness_path}"

    cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        app_import,
        "--host",
        host,
        "--port",
        str(port),
    ]
    if reload_enabled:
        cmd.append("--reload")

    _append_log(launcher_log, f"Launching Uvicorn command: {' '.join(cmd)}")
    server_log.parent.mkdir(parents=True, exist_ok=True)
    server_log_fh = server_log.open("a", encoding="utf-8", buffering=1)

    proc = subprocess.Popen(
        cmd,
        cwd=str(project_root),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
    )

    pid_payload = {
        "pid": proc.pid,
        "host": host,
        "port": port,
        "app_import": app_import,
        "started_at_utc": _utc_now(),
        "launcher_log": str(launcher_log),
        "server_log": str(server_log),
    }
    pid_file.write_text(json.dumps(pid_payload, indent=2), encoding="utf-8")
    _append_log(launcher_log, f"Recorded launcher-owned PID {proc.pid} to {pid_file.name}")

    ready_event = threading.Event()
    early_lines: queue.Queue[str] = queue.Queue()

    def _stream_reader() -> None:
        assert proc.stdout is not None
        for line in proc.stdout:
            server_log_fh.write(line)
            server_log_fh.flush()
            if ready_event.is_set():
                sys.stdout.write(line)
                sys.stdout.flush()
            else:
                early_lines.put(line)

    reader = threading.Thread(target=_stream_reader, daemon=True)
    reader.start()

    # Poll actual health endpoint until healthy or startup timeout expires
    deadline = time.monotonic() + timeout_sec
    healthy = False
    readiness_summary = "unknown"
    last_error = "No HTTP response received within startup timeout."

    with httpx.Client(trust_env=False, timeout=2.0) as client:
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                last_error = f"Uvicorn process exited prematurely with code {proc.returncode}."
                break
            try:
                resp = client.get(health_url)
                if resp.status_code == 200 and resp.json().get("status") == "healthy":
                    healthy = True
                    # Non-blocking verification of docs, OpenAPI, and readiness status
                    try:
                        rd = client.get(readiness_url)
                        if rd.status_code == 200:
                            rd_json = rd.json()
                            readiness_summary = (
                                f"status={rd_json.get('status')}, "
                                f"scoring_ready={rd_json.get('scoring_ready')}, "
                                f"fallback={rd_json.get('fallback_mode')}"
                            )
                        client.get(openapi_url)
                        client.get(docs_url)
                        client.get(redoc_url)
                    except Exception as extra_exc:
                        _append_log(launcher_log, f"Optional doc/readiness probe warning: {type(extra_exc).__name__}")
                    break
                last_error = f"Health check returned HTTP {resp.status_code}"
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {exc}"
            time.sleep(0.4)

    if not healthy:
        print("\n[ERROR] CASTGUARD backend failed health verification during startup.")
        print(f"[ERROR] Reason: {last_error}")
        print("[ERROR] Diagnostic startup output:")
        while not early_lines.empty():
            sys.stdout.write("  " + early_lines.get_nowait())
        sys.stdout.flush()
        _append_log(launcher_log, f"Startup FAILED: {last_error}")
        if proc.poll() is None:
            _kill_process_tree(proc.pid)
        if pid_file.exists():
            try:
                current = json.loads(pid_file.read_text(encoding="utf-8"))
                if current.get("pid") == proc.pid:
                    pid_file.unlink()
            except Exception:
                pass
        server_log_fh.close()
        return 1

    _append_log(launcher_log, f"Health check PASSED at {health_url} ({readiness_summary})")

    print()
    print("=========================================")
    print("          CASTGUARD BACKEND")
    print("=========================================")
    print()
    print("[OK] Python Environment")
    print("[OK] Virtual Environment")
    print("[OK] Dependency Check")
    print("[OK] Application Import")
    print("[OK] FastAPI Startup")
    print("[OK] Backend Health Check")
    print()
    print("BACKEND STATUS: RUNNING")
    print(f"READINESS GATE: {readiness_summary}")
    print()
    print("LOCAL API:")
    print(base_url)
    print()
    print("SWAGGER UI:")
    print(docs_url)
    print()
    print("REDOC:")
    print(redoc_url)
    print()
    print("OPENAPI JSON:")
    print(openapi_url)
    print()
    print(f"LAUNCHER LOG: {launcher_log}")
    print(f"SERVER LOG  : {server_log}")
    print()
    print("=========================================")
    print("SERVER LOGS:")
    print("=========================================")

    while not early_lines.empty():
        sys.stdout.write(early_lines.get_nowait())
    sys.stdout.flush()
    ready_event.set()

    if auto_open:
        _append_log(launcher_log, f"Opening browser tabs: {docs_url}, {redoc_url}, {openapi_url}")
        _open_url_safely(docs_url)
        time.sleep(0.3)
        _open_url_safely(redoc_url)
        time.sleep(0.3)
        _open_url_safely(openapi_url)
    else:
        _append_log(launcher_log, "Browser auto-open skipped (CASTGUARD_AUTO_OPEN_BROWSER=0).")

    rc = 0
    try:
        rc = proc.wait()
        # If stopped externally via STOP.bat after passing startup health check, treat as clean exit.
        if rc != 0 and not pid_file.exists():
            print("\n[INFO] CASTGUARD backend was stopped via STOP.bat.")
            _append_log(launcher_log, f"Process terminated via STOP.bat (original rc={rc}); reporting clean shutdown.")
            rc = 0
    except KeyboardInterrupt:
        print("\n[INFO] CTRL+C received. Stopping CASTGUARD backend cleanly...")
        _append_log(launcher_log, "KeyboardInterrupt received; terminating Uvicorn tree.")
        _kill_process_tree(proc.pid)
        rc = 0
    finally:
        reader.join(timeout=2.0)
        server_log_fh.close()
        if pid_file.exists():
            try:
                current = json.loads(pid_file.read_text(encoding="utf-8"))
                if current.get("pid") == proc.pid:
                    pid_file.unlink()
            except Exception:
                pass
        _append_log(launcher_log, f"Backend runner exited with code {rc}.")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
