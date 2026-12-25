"""Exercise the same native PostgreSQL check that a fresh checkout uses."""

import os
import subprocess
import sys

import pytest

from scripts import check_postgres


def test_native_postgres(tmp_path):
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        pytest.skip("PostgreSQL requires an unprivileged user")
    try:
        check_postgres.binary_dir()
    except SystemExit as exc:
        if os.environ.get("PG_BINDIR"):
            raise
        pytest.skip(str(exc))

    # Use a different working directory and an isolated temp location. A clean
    # run must leave no cluster files behind, even if the caller has overrides.
    env = os.environ.copy()
    env.update(TMPDIR=str(tmp_path), TEMP=str(tmp_path), TMP=str(tmp_path))
    env.update(GENERATOR_PRODUCTS="1", PGDATABASE="unrelated_database")
    result = subprocess.run(
        [sys.executable, str(check_postgres.ROOT / "scripts/check_postgres.py")],
        env=env,
        cwd=tmp_path,
        text=True,
        capture_output=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "PASS: schema and constraint checks" in result.stdout
    assert "PASS: both loads" in result.stdout
    assert not list(tmp_path.glob("commerce-check-*"))
