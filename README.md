# Customer & Revenue Analytics Platform

How much cash did an order actually bring in if a refund arrives before its
payment and the importer restarts halfway through the batch? This project
uses synthetic commerce data to explore that question on a single machine.

## What runs today

- Python 3.12 generates repeatable customers and products from a seed and a
  fixed timestamp. The loader inserts them into native PostgreSQL.
- The [commerce schema](source_systems/commerce_db/init/001_create_schema.sql)
  defines customers, products, orders and order items. It checks row totals,
  currencies, quantities and foreign keys.
- The [local check](scripts/check_postgres.py) creates a disposable database,
  exercises the SQL constraints and loads the same fixtures twice. The second
  load should insert zero new rows.

Order generation, payments, refunds, the incremental ledger and the reporting
interface are planned work. The current order test uses a small SQL fixture
that rolls back. The default order count in the generator config is reserved
for future use.

## Quick start on a local machine

Use Python 3.12 and a native PostgreSQL installation with server tools.
The local check needs no Docker daemon, cloud account, running database
service or personal credentials. The commands below run from the project root.

### Check the database without installing Python packages

```sh
python scripts/check_postgres.py --schema-only
```

As a regular user, run this even if PostgreSQL is initially stopped. The
script finds `initdb`, `pg_ctl`, `postgres` and `psql` via PATH or `pg_config`.
It starts a fresh cluster on a loopback port with a temporary password,
applies the schema with `psql`, runs the [SQL smoke test](tests/integration/commerce_schema_smoke.sql)
and shuts down the cluster. Temporary data is removed on exit. Use
`python3` if that is the Python 3.12 interpreter on your system.

If the tools are outside PATH, set `PG_BINDIR` to their actual directory.
For example, on a Linux host with PostgreSQL 16 installed there, run

```sh
PG_BINDIR=/usr/lib/postgresql/16/bin python3 scripts/check_postgres.py --schema-only
```

In Windows PowerShell, an example setting is
`$env:PG_BINDIR = 'C:\Program Files\PostgreSQL\16\bin'`.
A client-only installation lacks the server programs. Linux users should run
the check under their regular account because PostgreSQL refuses to run as root.

### Load the synthetic data and run the test suite

With [uv](https://docs.astral.sh/uv/) installed, use the committed lockfile.

```sh
uv sync --locked --dev
uv run --locked python scripts/check_postgres.py
uv run --locked python -m pytest -q
```

For a Python environment with pip and a local package mirror, the generator
can also be run without uv.

```sh
python -m pip install -r requirements.txt
python scripts/check_postgres.py
```

The full check needs Faker, Pydantic and Psycopg. Initial package installation
requires a mirror, cached wheels or a local wheel directory. For an isolated
machine with matching wheels available, run
`python -m pip install --no-index --find-links /path/to/wheels -r requirements.txt`.
With a populated uv cache, add `--offline` to the uv commands.
Once installed, the checks run locally. The schema-only command needs no
package mirror. The full test suite uses pytest from the dev dependencies.

On a fresh cluster the two passes should produce these counts.

| Load | New customers | New products | Customers stored | Products stored |
| --- | ---: | ---: | ---: | ---: |
| First | 3,000 | 50 | 3,000 | 50 |
| Repeat | 0 | 0 | 3,000 | 50 |

The loader ignores conflicts on existing IDs. This checks repeat insertion
of the same seed. It does not reconcile changes to previously loaded rows.
The integration test skips when server tools are absent or the user is root.
Use the explicit check above to require a working native database.

### Keep a database for development

To keep the data, use a separate empty local database you control. With
PostgreSQL running and your local connection settings configured, run these
commands once for a fresh database.

```sh
createdb commerce_oltp
psql -X -v ON_ERROR_STOP=1 -d commerce_oltp -f source_systems/commerce_db/init/001_create_schema.sql
psql -X -v ON_ERROR_STOP=1 -d commerce_oltp -f tests/integration/commerce_schema_smoke.sql
```

Set `COMMERCE_DB_HOST`, `COMMERCE_DB_HOST_PORT`, `COMMERCE_DB_NAME`,
`COMMERCE_DB_USER` and `COMMERCE_DB_PASSWORD` in your local environment for
that same database. Run `uv run --locked python -m generator.load_commerce`.
The loader reads exported variables directly. Keep local secrets out of Git.
The full Git checkout also includes an optional `docker/compose.yaml` for
developers who already use Docker. Its default host port is 5433.

## Planned reconciliation engine

The next step is a Python engine that decides how duplicate deliveries,
out-of-order refunds and interrupted commits affect each order. PostgreSQL
will hold the event log, per-source checkpoints and derived tables in separate
schemas. A local Streamlit view can later display differences between the
incremental result and an independent rebuild.

Two proposed acceptance tests will measure correctness. One replays 1.2 million
unique events plus duplicates and injects 100 process exits. The other explores
2,000 shorter, seeded failure schedules and reduces any failing case to a small
reproducible example. The exact pass conditions are in the design.

- [Design and worked example](docs/blueprint.md)
- [Milestones and verification plan](docs/implementation_plan.md)

## Export the offline source

From a clean checkout, this command packages the committed Python code, SQL,
tests, dependency manifests, documentation and license. It excludes local
environments, database files, credentials, CI and container configuration.

```sh
git archive --format=zip --output=../Customer-Revenue-Offline.zip HEAD LICENSE README.md .python-version pyproject.toml uv.lock requirements.txt docs generator scripts source_systems tests
```

## License

[MIT](LICENSE)
