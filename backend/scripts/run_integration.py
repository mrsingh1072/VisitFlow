"""Run every backend test, optionally with a NEW disposable local PostgreSQL cluster."""
import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile

BACKEND = Path(__file__).resolve().parents[1]

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--postgres-bin", type=Path, help="Directory containing initdb and pg_ctl; never an existing data directory")
    parser.add_argument("--artifacts", type=Path, default=BACKEND / "test-results/integration")
    args = parser.parse_args()
    args.artifacts.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env.update(APP_ENV="test", DATABASE_URL="sqlite:///:memory:")
    env.pop("VISITFLOW_TEST_POSTGRES_URL", None)
    env.pop("VISITFLOW_TEST_POSTGRES_ISOLATED", None)
    temporary = None
    started = False
    try:
        if args.postgres_bin:
            binary = args.postgres_bin.resolve()
            initdb, ctl = binary / "initdb.exe", binary / "pg_ctl.exe"
            if not initdb.is_file() or not ctl.is_file():
                parser.error("PostgreSQL binaries not found")
            temporary = tempfile.TemporaryDirectory(prefix="visitflow-phase5-pg-")
            folder = Path(temporary.name).resolve()
            assert folder.parent == Path(tempfile.gettempdir()).resolve()
            data = folder / "data"
            with socket.socket() as probe:
                probe.bind(("127.0.0.1", 0))
                port = probe.getsockname()[1]
            subprocess.run([str(initdb), "-D", str(data), "-U", "visitflow_test", "-A", "trust",
                "--encoding=UTF8", "--locale=C", "--no-sync", "--no-instructions"], check=True)
            # Loopback only, random unused port, brand new directory. Existing services are untouched.
            subprocess.run([str(ctl), "-D", str(data), "-l", str(folder / "postgres.log"),
                "-o", f"-h 127.0.0.1 -p {port} -F -c max_connections=30", "-w", "start"], check=True)
            started = True
            import psycopg
            with psycopg.connect(host="127.0.0.1", port=port, user="visitflow_test", dbname="postgres", autocommit=True) as conn:
                conn.execute("CREATE DATABASE visitflow_phase5")
                print("Isolated PostgreSQL:", conn.execute("SHOW server_version").fetchone()[0], flush=True)
            env.update(VISITFLOW_TEST_POSTGRES_URL=f"postgresql+psycopg://visitflow_test@127.0.0.1:{port}/visitflow_phase5",
                       VISITFLOW_TEST_POSTGRES_ISOLATED="1")
        else:
            print("SQLite only: live PostgreSQL is NOT being tested.", flush=True)
        return subprocess.run([sys.executable, "-m", "pytest", "-q",
            "--junitxml=" + str(args.artifacts / "backend.xml")], cwd=BACKEND, env=env).returncode
    finally:
        if started:
            subprocess.run([str(ctl), "-D", str(data), "-m", "fast", "-w", "stop"], check=True)
        if temporary:
            temporary.cleanup()

if __name__ == "__main__":
    raise SystemExit(main())
