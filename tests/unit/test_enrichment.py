import pytest

from nyc_green_taxi_pipeline.transformations.enrichment import enrich_trip_zones


def make_zones(spark):
    return spark.createDataFrame(
        [
            (1, "Manhattan", "Midtown", "Yellow Zone"),
            (2, "Queens", "Astoria", "Boro Zone"),
            (3, "Brooklyn", "Bedford", "Boro Zone"),
        ],
        ["location_id", "borough", "zone", "service_zone"],
    )


def test_join_dataframes_adds_all_pickup_and_dropoff_zone_columns(spark):
    trips = spark.createDataFrame(
        [(1, 2, 10.0)],
        ["pu_location_id", "do_location_id", "fare_amount"],
    )

    result = enrich_trip_zones(trips, make_zones(spark))

    assert result.columns == [
        "pu_location_id",
        "do_location_id",
        "fare_amount",
        "pu_borough",
        "pu_zone",
        "pu_service_zone",
        "do_borough",
        "do_zone",
        "do_service_zone",
    ]
    row = result.first()
    assert row.pu_borough == "Manhattan"
    assert row.pu_zone == "Midtown"
    assert row.pu_service_zone == "Yellow Zone"
    assert row.do_borough == "Queens"
    assert row.do_zone == "Astoria"
    assert row.do_service_zone == "Boro Zone"


def test_join_dataframes_keeps_unmatched_trips_with_null_zone_fields(spark):
    trips = spark.createDataFrame(
        [(3, 99, 20.0)],
        ["pu_location_id", "do_location_id", "fare_amount"],
    )

    result = enrich_trip_zones(trips, make_zones(spark))

    assert result.count() == 1
    row = result.first()
    assert row.fare_amount == 20.0
    assert row.pu_borough == "Brooklyn"
    assert row.pu_zone == "Bedford"
    assert row.pu_service_zone == "Boro Zone"
    assert row.do_borough is None
    assert row.do_zone is None
    assert row.do_service_zone is None


def test_duplicate_zone_ids_cannot_multiply_revenue(spark):
    zones = make_zones(spark)
    trips = spark.createDataFrame([(1, 2)], ["pu_location_id", "do_location_id"])
    with pytest.raises(ValueError, match="LocationID"):
        enrich_trip_zones(trips, zones.union(zones))
