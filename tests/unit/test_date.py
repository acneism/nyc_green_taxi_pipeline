from datetime import datetime

from pyspark.sql import types as T

from nyc_green_taxi_pipeline.transformations.date import date_columns


def test_date_columns_adds_pickup_year_and_month(spark):
    df = spark.createDataFrame(
        [
            (datetime(2023, 1, 5, 8, 0),),
            (datetime(2024, 12, 31, 23, 0),),
        ],
        ["lpep_pickup_datetime"],
    )

    result = date_columns(df)

    assert result.columns == ["lpep_pickup_datetime", "pickup_year", "pickup_month"]
    assert isinstance(result.schema["pickup_year"].dataType, T.IntegerType)
    assert isinstance(result.schema["pickup_month"].dataType, T.IntegerType)
    assert {(row.pickup_year, row.pickup_month) for row in result.collect()} == {
        (2023, 1),
        (2024, 12),
    }
