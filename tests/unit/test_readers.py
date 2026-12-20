from datetime import datetime

import pytest
from pyspark.sql import types as T

from nyc_green_taxi_pipeline.io.readers import read_green_raw, read_zone_lookup_raw
from nyc_green_taxi_pipeline.schemas.raw import GREEN_RAW_SCHEMA


def test_read_green_raw_raises_when_directory_has_no_matching_files(spark, tmp_path):
    with pytest.raises(FileNotFoundError, match="No .parquet"):
        read_green_raw(spark, tmp_path)


def test_read_green_raw_reads_all_files_and_adds_source_file(spark, tmp_path):
    first = spark.createDataFrame(
        [
            {
                "VendorID": 1,
                "lpep_pickup_datetime": datetime(2023, 1, 1, 10),
                "trip_distance": 2.5,
            }
        ],
        GREEN_RAW_SCHEMA,
    ).drop("ehail_fee")
    second = first.withColumn("trip_distance", first.trip_distance.cast("int"))
    first.write.mode("overwrite").parquet(
        str(tmp_path / "green_tripdata_2023-01.parquet")
    )
    second.write.mode("overwrite").parquet(
        str(tmp_path / "green_tripdata_2023-02.parquet")
    )

    result = read_green_raw(spark, tmp_path)

    assert result.columns == GREEN_RAW_SCHEMA.fieldNames() + ["source_file"]
    assert result.count() == 2
    assert {row.source_file for row in result.collect()} == {
        "green_tripdata_2023-01.parquet",
        "green_tripdata_2023-02.parquet",
    }
    assert isinstance(result.schema["VendorID"].dataType, T.LongType)
    assert isinstance(
        result.schema["lpep_pickup_datetime"].dataType, T.TimestampNTZType
    )
    assert isinstance(result.schema["trip_distance"].dataType, T.DoubleType)
    assert {row.ehail_fee for row in result.collect()} == {None}


def test_read_green_raw_ignores_columns_not_present_in_schema(spark, tmp_path):
    df = spark.createDataFrame([{"VendorID": 1}], GREEN_RAW_SCHEMA).selectExpr(
        "*", "1 as unknown_column"
    )
    df.write.mode("overwrite").parquet(str(tmp_path / "green_tripdata_2023-03.parquet"))

    result = read_green_raw(spark, tmp_path)

    assert "unknown_column" not in result.columns
    assert result.columns == GREEN_RAW_SCHEMA.fieldNames() + ["source_file"]


def test_missing_required_field_fails_before_silver_write(spark, tmp_path):
    df = spark.createDataFrame([{"VendorID": 1}], GREEN_RAW_SCHEMA).drop("total_amount")
    df.write.parquet(str(tmp_path / "green_tripdata_2023-01.parquet"))
    with pytest.raises(ValueError, match="total_amount"):
        read_green_raw(spark, tmp_path)


def test_read_green_raw_ignores_parquet_files_with_other_names(spark, tmp_path):
    df = spark.createDataFrame([(1,)], ["VendorID"])
    df.write.mode("overwrite").parquet(str(tmp_path / "other_data.parquet"))

    with pytest.raises(FileNotFoundError, match="No .parquet"):
        read_green_raw(spark, tmp_path)


def test_read_zone_lookup_raw_reads_csv_with_header(spark, tmp_path):
    (tmp_path / "taxi_zone_lookup.csv").write_text(
        "LocationID,Borough,Zone,service_zone\n"
        "1,EWR,Newark Airport,EWR\n"
        "2,Queens,Astoria,Boro Zone\n",
        encoding="utf-8",
    )

    result = read_zone_lookup_raw(spark, tmp_path)

    assert result.columns == ["LocationID", "Borough", "Zone", "service_zone"]
    assert {
        (row.LocationID, row.Borough, row.Zone, row.service_zone)
        for row in result.collect()
    } == {
        (1, "EWR", "Newark Airport", "EWR"),
        (2, "Queens", "Astoria", "Boro Zone"),
    }
