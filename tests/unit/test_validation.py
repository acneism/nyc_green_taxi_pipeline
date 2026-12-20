from datetime import datetime
from decimal import Decimal

from pyspark.sql import types as T

from nyc_green_taxi_pipeline.quality.validation import (
    INT_COLS,
    MONEY_COLS,
    clean_green_trips,
)

TRIP_SCHEMA = """
    vendor_id long,
    lpep_pickup_datetime timestamp_ntz,
    lpep_dropoff_datetime timestamp_ntz,
    store_and_fwd_flag string,
    ratecode_id long,
    pu_location_id long,
    do_location_id long,
    passenger_count long,
    trip_distance double,
    fare_amount double,
    extra double,
    mta_tax double,
    tip_amount double,
    tolls_amount double,
    ehail_fee double,
    improvement_surcharge double,
    total_amount double,
    payment_type long,
    trip_type long,
    congestion_surcharge double,
    source_file string
"""

BASE_TRIP = {
    "vendor_id": 1,
    "lpep_pickup_datetime": datetime(2023, 5, 1, 10, 0),
    "lpep_dropoff_datetime": datetime(2023, 5, 1, 10, 20),
    "store_and_fwd_flag": "N",
    "ratecode_id": 1,
    "pu_location_id": 1,
    "do_location_id": 2,
    "passenger_count": 2,
    "trip_distance": 1.5,
    "fare_amount": 10.0,
    "extra": 0.0,
    "mta_tax": 0.5,
    "tip_amount": 1.0,
    "tolls_amount": 0.0,
    "ehail_fee": None,
    "improvement_surcharge": 0.3,
    "total_amount": 12.3,
    "payment_type": 1,
    "trip_type": 1,
    "congestion_surcharge": 0.0,
    "source_file": "green_tripdata_2023-05.parquet",
}


def make_trips(spark, *overrides):
    rows = []
    for override in overrides:
        row = dict(BASE_TRIP)
        row.update(override)
        rows.append(row)
    return spark.createDataFrame(rows, schema=TRIP_SCHEMA)


def test_clean_green_trips_casts_integer_columns(spark):
    result = clean_green_trips(make_trips(spark, {}))

    for column in INT_COLS:
        assert isinstance(result.schema[column].dataType, T.IntegerType)


def test_clean_green_trips_casts_money_columns_to_decimal(spark):
    result = clean_green_trips(make_trips(spark, {}))

    for column in MONEY_COLS:
        assert result.schema[column].dataType == T.DecimalType(10, 2)


def test_clean_green_trips_casts_timestamps(spark):
    result = clean_green_trips(make_trips(spark, {}))

    assert isinstance(
        result.schema["lpep_pickup_datetime"].dataType, T.TimestampNTZType
    )
    assert isinstance(
        result.schema["lpep_dropoff_datetime"].dataType, T.TimestampNTZType
    )


def test_clean_green_trips_drops_ehail_fee_when_all_values_are_null(spark):
    result = clean_green_trips(make_trips(spark, {}))

    assert "ehail_fee" not in result.columns


def test_clean_green_trips_keeps_ehail_fee_when_any_value_is_present(spark):
    result = clean_green_trips(
        make_trips(
            spark,
            {"ehail_fee": 1.25},
            {"vendor_id": 2},
        )
    )

    assert "ehail_fee" in result.columns
    assert result.schema["ehail_fee"].dataType == T.DecimalType(10, 2)
    assert {row.ehail_fee for row in result.collect()} == {None, Decimal("1.25")}


def test_clean_green_trips_filters_out_non_positive_trip_distance(spark):
    result = clean_green_trips(
        make_trips(
            spark,
            {"trip_distance": 1.0},
            {"vendor_id": 2, "trip_distance": 0.0},
            {"vendor_id": 3, "trip_distance": -1.0},
            {"vendor_id": 4, "trip_distance": float("nan")},
            {"vendor_id": 5, "trip_distance": float("inf")},
        )
    )

    assert {row.vendor_id for row in result.collect()} == {1}


def test_clean_green_trips_filters_out_non_positive_passenger_count(spark):
    result = clean_green_trips(
        make_trips(
            spark,
            {"passenger_count": 1},
            {"vendor_id": 2, "passenger_count": 0},
            {"vendor_id": 3, "passenger_count": -1},
            {"vendor_id": 4, "passenger_count": None},
        )
    )

    assert {row.vendor_id for row in result.collect()} == {1}


def test_clean_green_trips_filters_out_negative_total_amount(spark):
    result = clean_green_trips(
        make_trips(
            spark,
            {"total_amount": 0.0},
            {"vendor_id": 2, "total_amount": -0.01},
            {"vendor_id": 3, "total_amount": 5.0},
        )
    )

    assert {row.vendor_id for row in result.collect()} == {1, 3}


def test_clean_green_trips_keeps_only_2023_and_2024_pickups(spark):
    result = clean_green_trips(
        make_trips(
            spark,
            {"lpep_pickup_datetime": datetime(2022, 12, 31, 23, 59)},
            {"vendor_id": 2, "lpep_pickup_datetime": datetime(2023, 1, 1, 0, 0)},
            {"vendor_id": 3, "lpep_pickup_datetime": datetime(2024, 12, 31, 23, 59)},
            {"vendor_id": 4, "lpep_pickup_datetime": datetime(2025, 1, 1, 0, 0)},
        )
    )

    assert {row.vendor_id for row in result.collect()} == {2, 3}


def test_clean_green_trips_drops_source_file(spark):
    result = clean_green_trips(make_trips(spark, {}))

    assert "source_file" not in result.columns


def test_clean_green_trips_drops_duplicates_after_removing_source_file(spark):
    result = clean_green_trips(
        make_trips(
            spark,
            {"source_file": "green_tripdata_2023-05.parquet"},
            {"source_file": "green_tripdata_2023-06.parquet"},
        )
    )

    assert result.count() == 1
