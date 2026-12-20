import pytest

from nyc_green_taxi_pipeline.io.writers import write_green_taxi_trips


def test_write_green_taxi_trips_partitions_by_pickup_year_and_month(spark, tmp_path):
    df = spark.createDataFrame(
        [(1, 2023, 1), (2, 2023, 1), (3, 2023, 2)],
        ["trip_id", "pickup_year", "pickup_month"],
    )
    output = tmp_path / "silver"

    write_green_taxi_trips(df, output)

    result = spark.read.parquet(str(output))
    assert result.count() == 3
    assert (output / "pickup_year=2023" / "pickup_month=1").is_dir()
    assert (output / "pickup_year=2023" / "pickup_month=2").is_dir()


def test_write_green_taxi_trips_overwrites_by_default(spark, tmp_path):
    first = spark.createDataFrame(
        [(1, 2023, 1)], ["trip_id", "pickup_year", "pickup_month"]
    )
    second = spark.createDataFrame(
        [(2, 2023, 1)], ["trip_id", "pickup_year", "pickup_month"]
    )
    output = tmp_path / "silver"

    write_green_taxi_trips(first, output)
    write_green_taxi_trips(second, output)

    assert [row.trip_id for row in spark.read.parquet(str(output)).collect()] == [2]


def test_write_green_taxi_trips_append_mode_keeps_existing_rows(spark, tmp_path):
    first = spark.createDataFrame(
        [(1, 2023, 1)], ["trip_id", "pickup_year", "pickup_month"]
    )
    second = spark.createDataFrame(
        [(2, 2023, 1)], ["trip_id", "pickup_year", "pickup_month"]
    )
    output = tmp_path / "silver"

    write_green_taxi_trips(first, output)
    write_green_taxi_trips(second, output, mode="append")

    assert {row.trip_id for row in spark.read.parquet(str(output)).collect()} == {1, 2}


def test_empty_overwrite_preserves_previous_silver(spark, tmp_path):
    output = tmp_path / "silver"
    output.mkdir()
    marker = output / "previous"
    marker.touch()
    empty = spark.createDataFrame([], "trip_id int, pickup_year int, pickup_month int")
    with pytest.raises(ValueError, match="empty silver"):
        write_green_taxi_trips(empty, output)
    assert marker.exists()
