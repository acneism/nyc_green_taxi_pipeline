"""Publish only physical dbt marts, never raw records or external views."""

from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from nyc_green_taxi_pipeline.config.settings import ROOT_DIR as ROOT

DATA = ROOT / "data"
MARTS = ROOT / "nyc_green_taxi_dbt" / "models" / "marts"


def publish(source: Path, target: Path, tables: list[str]) -> None:
    if not tables:
        raise ValueError("No marts to publish")
    with TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / "marts.duckdb"
        with duckdb.connect() as db:
            source_path = source.as_posix().replace("'", "''")
            staged_path = staged.as_posix().replace("'", "''")
            db.execute(f"attach '{source_path}' as warehouse (read_only)")
            # Superset 6.1 uses DuckDB 1.x while dbt writes DuckDB 2.x.
            db.execute(f"attach '{staged_path}' as bi (storage_version 'v1.4.0')")
            for name in tables:
                if not name.startswith("mart_") or not name.isidentifier():
                    raise ValueError(f"Invalid mart name: {name}")
                db.execute(
                    f'create table bi.main."{name}" as from warehouse.main."{name}"'
                )
                if (
                    db.execute(f'select 1 from bi.main."{name}" limit 1').fetchone()
                    is None
                ):
                    raise ValueError(f"Empty mart: {name}")
        staged.replace(target)
    print(f"Published {len(tables)} marts: {target}")


if __name__ == "__main__":
    publish(
        DATA / "dev.duckdb",
        DATA / "marts.duckdb",
        sorted(path.stem for path in MARTS.glob("mart_*.sql")),
    )
