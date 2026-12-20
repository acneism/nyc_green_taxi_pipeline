from pyspark.sql import types as T

from nyc_green_taxi_pipeline.schemas.raw import GREEN_RAW_SCHEMA, ZONE_LOOKUP_RAW_SCHEMA


def test_green_raw_schema_preserves_expected_column_order():
    assert GREEN_RAW_SCHEMA.fieldNames() == [
        "VendorID",
        "lpep_pickup_datetime",
        "lpep_dropoff_datetime",
        "store_and_fwd_flag",
        "RatecodeID",
        "PULocationID",
        "DOLocationID",
        "passenger_count",
        "trip_distance",
        "fare_amount",
        "extra",
        "mta_tax",
        "tip_amount",
        "tolls_amount",
        "ehail_fee",
        "improvement_surcharge",
        "total_amount",
        "payment_type",
        "trip_type",
        "congestion_surcharge",
    ]


def test_green_raw_schema_uses_expected_types():
    actual = {field.name: type(field.dataType) for field in GREEN_RAW_SCHEMA.fields}

    assert actual == {
        "VendorID": T.LongType,
        "lpep_pickup_datetime": T.TimestampNTZType,
        "lpep_dropoff_datetime": T.TimestampNTZType,
        "store_and_fwd_flag": T.StringType,
        "RatecodeID": T.LongType,
        "PULocationID": T.LongType,
        "DOLocationID": T.LongType,
        "passenger_count": T.LongType,
        "trip_distance": T.DoubleType,
        "fare_amount": T.DoubleType,
        "extra": T.DoubleType,
        "mta_tax": T.DoubleType,
        "tip_amount": T.DoubleType,
        "tolls_amount": T.DoubleType,
        "ehail_fee": T.DoubleType,
        "improvement_surcharge": T.DoubleType,
        "total_amount": T.DoubleType,
        "payment_type": T.LongType,
        "trip_type": T.LongType,
        "congestion_surcharge": T.DoubleType,
    }


def test_zone_lookup_schema_uses_expected_types():
    actual = {
        field.name: type(field.dataType) for field in ZONE_LOOKUP_RAW_SCHEMA.fields
    }

    assert actual == {
        "LocationID": T.LongType,
        "Borough": T.StringType,
        "Zone": T.StringType,
        "service_zone": T.StringType,
    }
