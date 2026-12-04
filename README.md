# Customer & Revenue Analytics Platform

A production-minded analytics platform designed to
transform fragmented operational data into reliable
customer and revenue insights.

## Business Problem

Customer, payment, subscription, marketing and product
data often exist across separate systems, making
consistent business reporting difficult.

## Architecture

PostgreSQL / REST API / CSV / JSONL
→ dlt → BigQuery → dbt → Metabase

Apache Airflow will orchestrate the pipeline.

## Development Setup

Requirements: Python, uv and Git.

```bash
uv sync --locked
```

## Project Status

In development. Currently establishing the project
foundation.

All business data used in this project will be synthetic.

## Documentation

- [Project blueprint](docs/blueprint.md)
- [Implementation plan](docs/implementation_plan.md)
