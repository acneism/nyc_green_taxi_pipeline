# NYC Green Taxi Pipeline — developer commands.
#
# Prerequisites: uv (https://docs.astral.sh/uv/) and just (https://just.systems/).
# Run `just` to list all recipes.

set windows-shell := ["powershell.exe", "-NoLogo", "-NoProfile", "-Command"]

# DuckDB's table renderer uses box-drawing characters, which fail on cp1251.
export PYTHONIOENCODING := "utf-8"

# List available recipes.
default:
    @just --list

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------

# Install/sync Python dependencies from uv.lock.
install:
    uv sync

# Show versions of the toolchain.
doctor:
    uv --version
    uv run python --version
    uv run dbt --version

# ---------------------------------------------------------------------------
# PySpark ETL: data/raw -> data/silver
# ---------------------------------------------------------------------------

# Run the Spark ETL job (raw parquet + zone lookup -> partitioned silver).
etl:
    uv run python -m nyc_green_taxi_pipeline.main

# ---------------------------------------------------------------------------
# dbt: data/silver -> DuckDB marts
# ---------------------------------------------------------------------------

# Check the dbt profile and DuckDB connection.
dbt-debug:
    uv run --directory nyc_green_taxi_dbt dbt debug

# Load dbt seed CSVs into DuckDB.
dbt-seed:
    uv run --directory nyc_green_taxi_dbt dbt seed

# Build dbt models; pass dbt flags after the recipe name.
dbt-run *args:
    uv run --directory nyc_green_taxi_dbt dbt run {{ args }}

# Run dbt tests; pass dbt flags after the recipe name.
dbt-test *args:
    uv run --directory nyc_green_taxi_dbt dbt test {{ args }}

# Full dbt build: seeds + models + tests in DAG order.
dbt-build *args:
    uv run --directory nyc_green_taxi_dbt dbt build {{ args }}

# Generate the dbt documentation site.
dbt-docs:
    uv run --directory nyc_green_taxi_dbt dbt docs generate

# Serve the generated dbt docs at http://localhost:8080.
dbt-docs-serve:
    uv run --directory nyc_green_taxi_dbt dbt docs serve

# Remove dbt artifacts (target/, dbt_packages/).
dbt-clean:
    uv run --directory nyc_green_taxi_dbt dbt clean

# ---------------------------------------------------------------------------
# Tests and code quality
# ---------------------------------------------------------------------------

# Run the test suite; pass pytest flags after the recipe name.
test *args:
    uv run pytest {{ args }}

# Run unit tests only.
test-unit:
    uv run pytest tests/unit

# Lint Python sources with ruff.
lint:
    uvx ruff check src tests utils

# Fix auto-fixable lint issues with ruff.
lint-fix:
    uvx ruff check --fix src tests utils

# Format Python sources with ruff.
format:
    uvx ruff format src tests utils

# Check formatting without modifying files.
format-check:
    uvx ruff format --check src tests utils

# ---------------------------------------------------------------------------
# End-to-end
# ---------------------------------------------------------------------------

# ETL followed by a full dbt build.
pipeline: etl dbt-build

# CI-style check: tests + dbt build.
ci: test dbt-build

# ---------------------------------------------------------------------------
# DuckDB inspection
# ---------------------------------------------------------------------------

# List tables in data/dev.duckdb.
tables:
    uv run python -c "import duckdb; duckdb.connect('data/dev.duckdb', read_only=True).sql('show tables').show()"

# Preview a table, e.g. `just preview mart_kpi_daily`.
preview table='mart_kpi_daily':
    uv run python -c "import duckdb, sys; duckdb.connect('data/dev.duckdb', read_only=True).sql(f'select * from {sys.argv[1]} limit 20').show()" {{ table }}

# Show the first KPI rows via utils/data.py.
kpi:
    uv run --directory utils python data.py

# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------

# Remove caches and dbt artifacts.
clean:
    uv run python -c "import shutil; [shutil.rmtree(p, ignore_errors=True) for p in ['.pytest_cache', '.ruff_cache', 'nyc_green_taxi_dbt/target', 'nyc_green_taxi_dbt/logs', 'nyc_green_taxi_dbt/dbt_packages']]"
    uv run python -c "import pathlib, shutil; [shutil.rmtree(p, ignore_errors=True) for root in ('src', 'tests', 'utils') for p in list(pathlib.Path(root).rglob('__pycache__'))]"

# Delete generated silver parquet data (asks for confirmation).
[confirm("Delete data/silver?")]
clean-silver:
    uv run python -c "import shutil; shutil.rmtree('data/silver', ignore_errors=True)"
