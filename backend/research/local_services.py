"""Disposable local services: no connections to, or deletion of, existing data."""
import os
import shutil
import socket
import subprocess
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path


def binary(name, package, relative):
    from importlib.util import find_spec
    found = shutil.which(name)
    if found:
        return found
    spec = find_spec(package)
    if spec and spec.origin:
        path = Path(spec.origin).parent / relative / name
        if path.is_file():
            return str(path)
    raise RuntimeError(f"Install {name} or the optional {package} package")


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


def wait_ready(process, port):
    for _ in range(150):
        if process.poll() is not None:
            raise RuntimeError(f"Service exited: {process.returncode}")
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=.2):
                return
        except OSError:
            time.sleep(.1)
    raise RuntimeError("Service startup timeout")


@contextmanager
def isolated_services(postgres=False):
    with tempfile.TemporaryDirectory(prefix="scientific-reviews-") as directory:
        root = Path(directory)
        processes = []
        previous = {}
        def set_value(key, value):
            previous[key] = os.environ.get(key)
            os.environ[key] = value
        try:
            port = free_port()
            redis = binary("redis-server", "redislite", "bin")
            with (root / "redis.log").open("w") as log:
                proc = subprocess.Popen([redis, "--bind", "127.0.0.1", "--port", str(port),
                    "--save", "", "--appendonly", "no", "--dir", directory], stdout=log, stderr=log)
            processes.append(proc)
            wait_ready(proc, port)
            set_value("REDIS_URL", f"redis://127.0.0.1:{port}/0")
            if postgres:
                port = free_port()
                initdb = binary("initdb", "pgserver", "pginstall/bin")
                server = binary("postgres", "pgserver", "pginstall/bin")
                path = str(root / "pgdata")
                subprocess.run([initdb, "-D", path, "-U", "sr_test", "-A", "trust",
                                "--no-locale", "-E", "UTF8"], check=True, stdout=subprocess.DEVNULL)
                with (root / "postgres.log").open("w") as log:
                    proc = subprocess.Popen([server, "-D", path, "-h", "127.0.0.1", "-p", str(port),
                        "-c", "unix_socket_directories="], stdout=log, stderr=log)
                processes.append(proc)
                wait_ready(proc, port)
                set_value("DATABASE_URL", f"postgresql+psycopg://sr_test@127.0.0.1:{port}/postgres")
            else:
                set_value("DATABASE_URL", f"sqlite:///{root / 'bench.db'}")
            set_value("SECRET_KEY", "isolated-local-test-only")
            set_value("SENTIMENT_PROVIDER", "context_lexicon")
            set_value("COLLECTION_ENABLED", "true")
            yield
        finally:
            for proc in reversed(processes):
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
            for key, value in previous.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value
