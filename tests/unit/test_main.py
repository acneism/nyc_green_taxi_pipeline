from datetime import datetime
from decimal import Decimal

import duckdb
import pytest
from pyspark.sql import SparkSession

import nyc_green_taxi_pipeline.main as pipeline_main
from nyc_green_taxi_pipeline.schemas.raw import GREEN_RAW_SCHEMA


def make_raw_rows():
    valid = {
        "VendorID": 1,
        "lpep_pickup_datetime": datetime(2023, 6, 15, 9, 0),
        "lpep_dropoff_datetime": datetime(2023, 6, 15, 9, 30),
        "store_and_fwd_flag": "N",
        "RatecodeID": 1,
        "PULocationID": 1,
        "DOLocationID": 2,
        "passenger_count": 2,
        "trip_distance": 3.2,
        "fare_amount": 15.0,
        "extra": 0.0,
        "mta_tax": 0.5,
        "tip_amount": 3.0,
        "tolls_amount": 0.0,
        "ehail_fee": None,
        "improvement_surcharge": 0.3,
        "total_amount": 20.5,
        "payment_type": 1,
        "trip_type": 1,
        "congestion_surcharge": 0.0,
    }
    invalid = {
        **valid,
        "VendorID": 2,
        "lpep_pickup_datetime": datetime(2022, 6, 15, 9, 0),
        "lpep_dropoff_datetime": datetime(2022, 6, 15, 9, 30),
    }
    return [valid, invalid]


def test_main_writes_cleaned_enriched_partitioned_output(spark, tmp_path, monkeypatch):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    silver_dir = tmp_path / "silver"
    spark.createDataFrame(make_raw_rows(), schema=GREEN_RAW_SCHEMA).write.mode(
        "overwrite"
    ).parquet(str(raw_dir / "green_tripdata_2023-06.parquet"))
    (raw_dir / "taxi_zone_lookup.csv").write_text(
        "LocationID,Borough,Zone,service_zone\n"
        "1,Manhattan,Midtown,Yellow Zone\n"
        "2,Queens,Astoria,Boro Zone\n",
        encoding="utf-8",
    )
    stopped = []
    monkeypatch.setattr(
        pipeline_main, "MONTHLY_FILES", ("green_tripdata_2023-06.parquet",)
    )
    monkeypatch.setattr(pipeline_main, "RAW_DIR", raw_dir)
    monkeypatch.setattr(pipeline_main, "SILVER_DIR", silver_dir)
    monkeypatch.setattr(pipeline_main, "get_spark", lambda: spark)
    monkeypatch.setattr(SparkSession, "stop", lambda self: stopped.append(self))

    pipeline_main.main()

    parquet = (silver_dir / "**/*.parquet").as_posix()
    with duckdb.connect() as db:
        assert db.execute(
            "select lpep_pickup_datetime, lpep_dropoff_datetime from read_parquet(?)",
            [parquet],
        ).fetchall() == [(datetime(2023, 6, 15, 9), datetime(2023, 6, 15, 9, 30))]

    result = spark.read.parquet(str(silver_dir))
    assert result.count() == 1
    row = result.first()
    assert row.pickup_year == 2023
    assert row.pickup_month == 6
    assert row.pu_borough == "Manhattan"
    assert row.pu_zone == "Midtown"
    assert row.pu_service_zone == "Yellow Zone"
    assert row.do_borough == "Queens"
    assert row.do_zone == "Astoria"
    assert row.do_service_zone == "Boro Zone"
    assert row.passenger_count == 2
    assert row.fare_amount == Decimal("15.00")
    assert row.total_amount == Decimal("20.50")
    assert "source_file" not in result.columns
    assert "ehail_fee" not in result.columns
    assert (silver_dir / "pickup_year=2023" / "pickup_month=6").is_dir()
    assert stopped == [spark]


def test_main_stops_spark_when_reading_fails(spark, tmp_path, monkeypatch):
    stopped = []
    monkeypatch.setattr(pipeline_main, "RAW_DIR", tmp_path)
    monkeypatch.setattr(pipeline_main, "SILVER_DIR", tmp_path / "silver")
    monkeypatch.setattr(pipeline_main, "get_spark", lambda: spark)
    monkeypatch.setattr(SparkSession, "stop", lambda self: stopped.append(self))

    with pytest.raises(FileNotFoundError):
        pipeline_main.main()

    assert stopped == [spark]
