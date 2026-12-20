from functools import reduce
from pathlib import Path

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from nyc_green_taxi_pipeline.schemas.raw import GREEN_RAW_SCHEMA, ZONE_LOOKUP_RAW_SCHEMA


def read_green_raw(
    spark: SparkSession, raw_dir: Path, *, filenames: tuple[str, ...] | None = None
) -> DataFrame:
    files = (
        sorted(raw_dir.glob("green_tripdata_*.parquet"))
        if filenames is None
        else [raw_dir / name for name in filenames]
    )
    if not files:
        raise FileNotFoundError(f"No .parquet files in {raw_dir}")
    missing = [path.name for path in files if not path.exists()]
    if missing:
        raise FileNotFoundError(
            f"Missing monthly files in {raw_dir}: {', '.join(missing)}"
        )

    frames = []
    for f in files:
        df = spark.read.parquet(f.as_uri())
        present = set(df.columns)
        required = set(GREEN_RAW_SCHEMA.fieldNames()) - {"ehail_fee"}
        if absent := required - present:
            raise ValueError(f"{f.name}: missing columns: {sorted(absent)}")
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
    return (
        spark.read.schema(ZONE_LOOKUP_RAW_SCHEMA)
        .option("header", "true")
        .option("enforceSchema", "false")
        .option("mode", "FAILFAST")
        .csv(str(raw_dir / "taxi_zone_lookup.csv"))
    )
