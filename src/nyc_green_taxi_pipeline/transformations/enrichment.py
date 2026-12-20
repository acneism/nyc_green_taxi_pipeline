from pyspark.sql import DataFrame
from pyspark.sql import functions as F


def enrich_trip_zones(trips: DataFrame, zones: DataFrame) -> DataFrame:
    # A duplicate dimension key would multiply both trips and revenue.
    stats = zones.agg(
        F.count("*").alias("rows"), F.countDistinct("location_id").alias("ids")
    ).first()
    if not stats.rows or stats.rows != stats.ids:
        raise ValueError(
            "Zone lookup must have unique, non-null LocationID values and at least one row"
        )

    for prefix in ("pu", "do"):
        key = f"{prefix}_location_id"
        lookup = zones.select(
            F.col("location_id").alias(key),
            *(
                F.col(field).alias(f"{prefix}_{field}")
                for field in ("borough", "zone", "service_zone")
            ),
        )
        trips = trips.join(F.broadcast(lookup), trips[key] == lookup[key], "left").drop(
            lookup[key]
        )
    return trips
