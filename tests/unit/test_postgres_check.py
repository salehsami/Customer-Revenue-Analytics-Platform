from pathlib import Path

import pytest

from scripts import check_postgres


def test_local_cluster_ignores_external_settings(monkeypatch):
    for name in (
        "PGHOSTADDR",
        "PGDATABASE",
        "PGSERVICE",
        "PGDATA",
        "PGPASSWORD",
        "COMMERCE_DB_HOST",
        "COMMERCE_DB_PASSWORD",
        "GENERATOR_CUSTOMERS",
    ):
        monkeypatch.setenv(name, "external-setting")

    first = check_postgres.local_env()
    second = check_postgres.local_env()
    assert first["PGHOST"] == first["COMMERCE_DB_HOST"] == "127.0.0.1"
    assert first["PGPORT"] == first["COMMERCE_DB_HOST_PORT"]
    assert 0 < int(first["PGPORT"]) <= 65535
    assert first["PGDATABASE"] == first["COMMERCE_DB_NAME"] == "postgres"
    assert first["PGUSER"] == first["COMMERCE_DB_USER"]
    assert first["PGPASSWORD"] == first["COMMERCE_DB_PASSWORD"]
    assert first["PGPASSWORD"] != second["PGPASSWORD"]
    assert first["PGPASSWORD"] != "external-setting"
    for name in ("PGHOSTADDR", "PGSERVICE", "PGDATA", "GENERATOR_CUSTOMERS"):
        assert name not in first


def test_invalid_binary_override_fails_before_initialization(monkeypatch, tmp_path):
    monkeypatch.setenv("PG_BINDIR", str(tmp_path))
    with pytest.raises(SystemExit, match="PG_BINDIR"):
        check_postgres.run_checks(tmp_path, schema_only=True)
    assert list(tmp_path.iterdir()) == []


def test_bundled_sql_paths_are_relative_to_project():
    for path in (check_postgres.SCHEMA, check_postgres.SMOKE):
        assert path.is_file()
        assert path.is_relative_to(Path(__file__).resolve().parents[2])
