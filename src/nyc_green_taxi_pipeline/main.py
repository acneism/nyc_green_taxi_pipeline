from nyc_green_taxi_pipeline.config.settings import RAW_DIR, SILVER_DIR
from nyc_green_taxi_pipeline.io.readers import read_green_raw, read_zone_lookup_raw
from nyc_green_taxi_pipeline.io.writers import write_green_taxi_trips
from nyc_green_taxi_pipeline.normalization.columns import snake_case_columns
from nyc_green_taxi_pipeline.quality.validation import clean_green_trips
from nyc_green_taxi_pipeline.session.spark import get_spark
from nyc_green_taxi_pipeline.transformations.date import date_columns
from nyc_green_taxi_pipeline.transformations.enrichment import enrich_trip_zones

MONTHLY_FILES = tuple(
    f"green_tripdata_{year}-{month:02}.parquet"
    for year in (2023, 2024)
    for month in range(1, 13)
)


def main() -> None:
    spark = get_spark()
    try:
        raw = read_green_raw(spark, RAW_DIR, filenames=MONTHLY_FILES)
        zones = read_zone_lookup_raw(spark, RAW_DIR)
        trips = clean_green_trips(snake_case_columns(raw))
        enriched = enrich_trip_zones(trips, snake_case_columns(zones))
        write_green_taxi_trips(date_columns(enriched), SILVER_DIR)
    finally:
        spark.stop()


if __name__ == "__main__":
    main()
