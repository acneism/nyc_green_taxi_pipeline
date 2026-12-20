from pyspark.sql import DataFrame
from pyspark.sql import functions as F

INT_COLS = [
    "vendor_id",
    "ratecode_id",
    "pu_location_id",
    "do_location_id",
    "passenger_count",
    "payment_type",
    "trip_type",
]
MONEY_COLS = [
    "fare_amount",
    "extra",
    "mta_tax",
    "tip_amount",
    "tolls_amount",
    "improvement_surcharge",
    "total_amount",
    "congestion_surcharge",
]


def clean_green_trips(df: DataFrame) -> DataFrame:
    # TLC records New York wall-clock times, not UTC instants. Keep Parquet
    # isAdjustedToUTC=false through the Spark -> DuckDB round trip.
    df = df.withColumns(
        {
            **{c: F.col(c).cast("int") for c in INT_COLS},
            **{c: F.col(c).cast("decimal(10,2)") for c in MONEY_COLS},
            **{
                c: F.col(c).cast("timestamp_ntz")
                for c in ("lpep_pickup_datetime", "lpep_dropoff_datetime")
            },
        }
    )

    if df.filter(F.col("ehail_fee").isNotNull()).limit(1).count() == 0:
        df = df.drop("ehail_fee")
    else:
        df = df.withColumn("ehail_fee", F.col("ehail_fee").cast("decimal(10,2)"))

    return (
        df.filter(
            (F.col("trip_distance") > 0) & (F.col("trip_distance") < float("inf"))
        )
        .filter(F.col("passenger_count") > 0)
        .filter(F.col("total_amount") >= 0)
        .filter(F.year("lpep_pickup_datetime").isin(2023, 2024))
        .drop("source_file")
        .dropDuplicates()
    )
