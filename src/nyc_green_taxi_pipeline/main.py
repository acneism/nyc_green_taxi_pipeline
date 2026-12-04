from nyc_green_taxi_pipeline.config.settings import (
    SILVER_DIR,
    RAW_DIR,
)
from nyc_green_taxi_pipeline.session.spark import get_spark
from nyc_green_taxi_pipeline.io.readers import (
    read_green_raw,
    read_zone_lookup_raw,
)
from nyc_green_taxi_pipeline.io.writers import write_green_taxi_trips
from nyc_green_taxi_pipeline.quality.validation import clean_green_trips
from nyc_green_taxi_pipeline.normalization.columns import snake_case_columns
from nyc_green_taxi_pipeline.transformations.date import date_columns
from nyc_green_taxi_pipeline.transformations.enrichment import join_dataframes


def main() -> None:
    spark = get_spark()

    try:
        green_taxi_df = read_green_raw(spark, RAW_DIR)
        zone_lookup_df = read_zone_lookup_raw(spark, RAW_DIR)

        green_taxi_df = snake_case_columns(green_taxi_df)
        zone_lookup_df = snake_case_columns(zone_lookup_df)

        green_taxi_df = clean_green_trips(green_taxi_df)
        green_taxi_df = join_dataframes(green_taxi_df, zone_lookup_df)
        green_taxi_df = date_columns(green_taxi_df)
        write_green_taxi_trips(green_taxi_df, SILVER_DIR)

    finally:
        spark.stop()


if __name__ == "__main__":
    main()
