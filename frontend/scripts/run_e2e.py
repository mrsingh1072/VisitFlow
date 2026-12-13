"""Run real-browser tests against an isolated migrated backend; never seed app data."""
from pathlib import Path
import argparse
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.error import URLError
from urllib.request import urlopen

FRONTEND = Path(__file__).resolve().parents[1]
BACKEND = FRONTEND.parent / "backend"
PYTHON = BACKEND / ".venv/Scripts/python.exe"
NODE = shutil.which("node")
CLI = FRONTEND / "node_modules/@playwright/test/cli.js"
VITE = FRONTEND / "node_modules/vite/bin/vite.js"

def port(preferred):
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", preferred))
        except OSError:
            probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]

def stop(process):
    if process.poll() is not None:
        return
    if os.name == "nt":
        # Only this runner's known child tree is targeted, never existing servers.
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        process.terminate()
    try:
        process.wait(timeout=8)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifacts", default=str(FRONTEND / "test-results"))
    args = parser.parse_args()
    output = Path(args.artifacts).resolve()
    output.mkdir(parents=True, exist_ok=True)
    if not PYTHON.exists() or not NODE or not CLI.exists() or not VITE.exists():
        raise SystemExit("Install backend dependencies and run npm ci before browser tests.")
    temporary = tempfile.TemporaryDirectory(prefix="visitflow-phase4-")
    folder = Path(temporary.name).resolve()
    assert folder.parent == Path(tempfile.gettempdir()).resolve() and folder.name.startswith("visitflow-phase4-")
    processes, handles = [], []
    result = 1
    try:
        api_port, ui_port, mcp_port = port(8014), port(5184), port(8015)
        api_url, ui_url = f"http://127.0.0.1:{api_port}", f"http://127.0.0.1:{ui_port}"
        env = os.environ.copy()
        env.pop("NO_COLOR", None)
        env.update(APP_ENV="test", DATABASE_URL="sqlite:///" + (folder / "isolated.db").as_posix(),
                   FRONTEND_URL=ui_url, VITE_API_BASE_URL=api_url, VISITFLOW_E2E_ISOLATED="1",
                   VISITFLOW_E2E_MCP_URL=f"http://127.0.0.1:{mcp_port}/mcp", VISITFLOW_E2E_PYTHON=str(PYTHON),
                   VISITFLOW_E2E_URL=ui_url, VISITFLOW_E2E_API_URL=api_url, VISITFLOW_E2E_ARTIFACTS=str(output))
        subprocess.run([str(PYTHON), "-m", "alembic", "upgrade", "head"], cwd=BACKEND, env=env, check=True)
        definitions = [
            ("backend", [str(PYTHON), "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(api_port)], BACKEND, api_url + "/health"),
            ("mcp", [str(PYTHON), "-m", "uvicorn", "app.mcp.server:app", "--host", "127.0.0.1", "--port", str(mcp_port)], BACKEND, None),
            ("frontend", [NODE, str(VITE), "--host", "127.0.0.1", "--port", str(ui_port), "--strictPort"], FRONTEND, ui_url),
        ]
        for name, command, cwd, url in definitions:
            handle = (output / (name + ".log")).open("w", encoding="utf-8")
            handles.append(handle)
            process = subprocess.Popen(command, cwd=cwd, env=env, stdout=handle, stderr=subprocess.STDOUT,
                creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0)
            processes.append(process)
            deadline = time.monotonic() + 30
            while True:
                if process.poll() is not None:
                    raise RuntimeError(f"{name} exited. Inspect {output / (name + '.log')}")
                try:
                    if name == "mcp":
                        with socket.create_connection(("127.0.0.1", mcp_port), timeout=2):
                            break
                    with urlopen(url, timeout=2) as response:
                        if response.status == 200:
                            break
                except (URLError, TimeoutError, ConnectionError):
                    if time.monotonic() >= deadline:
                        raise RuntimeError(f"{name} startup timed out")
                    time.sleep(.2)
        print(f"Isolated frontend: {ui_url}; backend: {api_url}", flush=True)
        result = subprocess.run([NODE, str(CLI), "test"], cwd=FRONTEND, env=env).returncode
    finally:
        for process in reversed(processes):
            stop(process)
        for handle in handles:
            handle.close()
        for attempt in range(30):
            try:
                temporary.cleanup()
                break
            except PermissionError:
                if attempt == 29:
                    raise
                time.sleep(.2)
    return result

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    raise SystemExit(main())
