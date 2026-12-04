from pathlib import Path
from nyc_green_taxi_pipeline.config.settings import DATAFRAME_WRITER_MODE as MODE

from pyspark.sql import DataFrame

def write_green_taxi_trips(df: DataFrame, output_path: Path, mode: str = MODE) -> None:
    df.write \
        .mode(mode) \
        .partitionBy("pickup_year", "pickup_month") \
        .parquet(str(output_path))