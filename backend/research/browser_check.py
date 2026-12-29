"""Reproduce the browser smoke test on isolated PostgreSQL and Redis.
Install npm dependencies and Chromium in frontend first. No user DB access.
Set CHROMIUM_PATH to an installed executable if needed.
"""
import os
from pathlib import Path
import subprocess
import sys
import time
import urllib.request
from research.local_services import isolated_services, free_port


def wait_http(url, proc):
    for _ in range(120):
        if proc.poll() is not None:
            raise RuntimeError(f"Process exited: {proc.returncode}")
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(.25)
    raise RuntimeError(f"Timeout: {url}")


def run():
    backend = Path(__file__).resolve().parents[1]
    frontend = backend.parent / "frontend"
    results = backend / "research" / "results"
    results.mkdir(exist_ok=True)
    env = os.environ.copy()
    env["DEMO_PASSWORD"] = "isolated-demo-password"
    port, web_port = free_port(), free_port()
    env["API_PROXY_TARGET"] = f"http://127.0.0.1:{port}"
    env["E2E_URL"] = f"http://127.0.0.1:{web_port}"
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=backend, env=env, check=True)
    subprocess.run([sys.executable, "-m", "scripts.seed_demo"], cwd=backend, env=env, check=True)
    processes = []
    try:
        for name, args, folder, url in [
            ("backend", [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(port)], backend, env["API_PROXY_TARGET"] + "/health"),
            ("vite", ["npm", "run", "dev", "--", "--host", "127.0.0.1", "--port", str(web_port), "--strictPort"], frontend, env["E2E_URL"]),
        ]:
            with (results / f"browser_{name}.log").open("w") as log:
                proc = subprocess.Popen(args, cwd=folder, env=env, stdout=log, stderr=log)
            processes.append(proc)
            wait_http(url, proc)
        with (results / "playwright.txt").open("w") as log:
            subprocess.run(["npm", "run", "e2e"], cwd=frontend, env=env, stdout=log, stderr=log, check=True)
        if os.environ.get("CAPTURE_SCREENSHOTS"):
            subprocess.run(["node", "e2e/capture.cjs"], cwd=frontend, env=env, check=True)
    finally:
        for proc in reversed(processes):
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()


if __name__ == "__main__":
    with isolated_services(postgres=True):
        run()
