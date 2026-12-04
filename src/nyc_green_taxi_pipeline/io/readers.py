from functools import reduce
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from nyc_green_taxi_pipeline.schemas.raw import GREEN_RAW_SCHEMA


def read_green_raw(spark: SparkSession, raw_dir: Path) -> DataFrame:
    files = sorted(raw_dir.glob("green_tripdata_*.parquet"))
    if not files:
        raise FileNotFoundError(f"No .parquet fine in {raw_dir}")

    frames = []
    for f in files:
        df = spark.read.parquet(f.as_uri())
        present = set(df.columns)
        frames.append(
            df.select(
                *[
                    (F.col(fld.name) if fld.name in present else F.lit(None))
                    .cast(fld.dataType)
                    .alias(fld.name)
                    for fld in GREEN_RAW_SCHEMA.fields
                ]
            ).withColumn("source_file", F.lit(f.name))
        )
    return reduce(DataFrame.unionByName, frames)

def read_zone_lookup_raw(spark: SparkSession, raw_dir: Path) -> DataFrame:
    df = (
        spark.read.option("header", "true")
        .option("mode", "FAILFAST")
        .csv(str(raw_dir / "taxi_zone_lookup.csv"))
    )
    return df