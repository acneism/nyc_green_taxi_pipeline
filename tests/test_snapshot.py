import duckdb
import pytest

from nyc_green_taxi_pipeline.io.snapshot import publish


def test_publish_isolated_marts_preserves_last_snapshot_on_error(tmp_path):
    source = tmp_path / "dev.duckdb"
    target = tmp_path / "marts.duckdb"
    with duckdb.connect(str(source)) as db:
        db.execute("create table mart_daily as select 42 as trips")
        db.execute("create table private_data as select 1 as id")
        db.execute("create table mart_empty (id int)")
    publish(source, target, ["mart_daily"])
    with pytest.raises(ValueError, match="Empty mart"):
        publish(source, target, ["mart_empty"])
    with duckdb.connect(str(target), read_only=True) as db:
        assert db.execute("show tables").fetchall() == [("mart_daily",)]
        assert db.execute("from mart_daily").fetchall() == [(42,)]
