"""Run the commerce checks in a disposable, loopback-only PostgreSQL cluster."""

import argparse
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = ROOT / "source_systems/commerce_db/init/001_create_schema.sql"
SMOKE = ROOT / "tests/integration/commerce_schema_smoke.sql"
TOOLS = ("initdb", "pg_ctl", "postgres", "psql")


def binary_dir() -> Path:
    """Find a single matching set of PostgreSQL client and server tools."""
    candidates = []
    if override := os.environ.get("PG_BINDIR"):
        candidates.append(Path(override))
    else:
        if initdb := shutil.which("initdb"):
            candidates.append(Path(initdb).parent)
        if pg_config := shutil.which("pg_config"):
            result = subprocess.run(
                [pg_config, "--bindir"], capture_output=True, text=True
            )
            if result.returncode == 0:
                candidates.append(Path(result.stdout.strip()))

    for directory in candidates:
        directory = directory.resolve()
        if all(shutil.which(name, path=str(directory)) for name in TOOLS):
            return directory
    raise SystemExit(
        "PostgreSQL server tools missing. Set PG_BINDIR to the directory "
        "containing initdb, pg_ctl, postgres and psql."
    )


def local_env() -> dict[str, str]:
    # Never inherit connection settings or generator overrides from a developer.
    env = {
        key: value
        for key, value in os.environ.items()
        if not key.upper().startswith(("PG", "COMMERCE_DB_", "GENERATOR_"))
    }
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])

    env.update(
        PGUSER="commerce_check",
        PGDATABASE="postgres",
        PGHOST="127.0.0.1",
        PGPORT=port,
        PGPASSWORD=secrets.token_urlsafe(32),
        PGCONNECT_TIMEOUT="5",
        PGSSLMODE="disable",
    )
    for option, name in (
        ("HOST", "PGHOST"),
        ("HOST_PORT", "PGPORT"),
        ("USER", "PGUSER"),
        ("NAME", "PGDATABASE"),
        ("PASSWORD", "PGPASSWORD"),
    ):
        env["COMMERCE_DB_" + option] = env[name]
    return env


def run_checks(work: Path, schema_only: bool) -> None:
    tools = binary_dir()
    env = local_env()
    data = work / "cluster"
    log = work / "server.log"
    password_file = work / "password"
    password_file.write_text(env["PGPASSWORD"] + "\n", encoding="ascii")

    def run(*cmd, **kwargs):
        return subprocess.run(cmd, cwd=ROOT, env=env, check=True, text=True, **kwargs)

    run(tools / "postgres", "--version")
    try:
        run(
            tools / "initdb",
            "-D",
            data,
            "-U",
            env["PGUSER"],
            "--encoding=UTF8",
            "--locale=C",
            "--auth=scram-sha-256",
            f"--pwfile={password_file}",
            stdout=subprocess.DEVNULL,
        )
    finally:
        password_file.unlink(missing_ok=True)

    with (data / "postgresql.conf").open("a", encoding="ascii") as conf:
        conf.write("\nlisten_addresses = '127.0.0.1'\nunix_socket_directories = ''\n")
        conf.write(f"port = {env['PGPORT']}\n")

    control = [tools / "pg_ctl", "-D", data, "-w", "-s"]
    psql = [tools / "psql", "-X", "-w", "-q", "-v", "ON_ERROR_STOP=1"]
    try:
        run(*control, "-l", log, "start")
        run(*psql, "-f", SCHEMA)
        run(*psql, "-f", SMOKE)
        print("PASS: schema and constraint checks", flush=True)
        if schema_only:
            return

        counts = """
            SELECT (SELECT count(*) FROM customers), (SELECT count(*) FROM products),
                   (SELECT count(*) FROM orders), (SELECT count(*) FROM order_items)
        """
        for attempt in (1, 2):
            run(sys.executable, "-m", "generator.load_commerce")
            result = run(*psql, "-At", "-c", counts, stdout=subprocess.PIPE)
            if result.stdout.strip() != "3000|50|0|0":
                raise SystemExit(
                    f"Unexpected table counts after load {attempt}: "
                    f"{result.stdout.strip()}"
                )
        print("PASS: both loads left 3,000 customers, 50 products and no orders")
    except subprocess.CalledProcessError:
        if log.exists():
            print(log.read_text(errors="replace")[-2000:], file=sys.stderr)
        raise
    finally:
        if (data / "postmaster.pid").exists():
            run(*control, "-m", "fast", "stop")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--schema-only",
        action="store_true",
        help="Run the SQL checks without installing any Python packages.",
    )
    args = parser.parse_args()
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        parser.error("Run as a regular user. PostgreSQL cannot run as root.")
    with tempfile.TemporaryDirectory(prefix="commerce-check-") as directory:
        run_checks(Path(directory).resolve(), args.schema_only)


if __name__ == "__main__":
    main()
