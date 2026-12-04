import pytest

from nyc_green_taxi_pipeline.normalization.columns import snake_case_columns, to_snake


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("VendorID", "vendor_id"),
        ("RatecodeID", "ratecode_id"),
        ("PULocationID", "pu_location_id"),
        ("DOLocationID", "do_location_id"),
        ("LocationID", "location_id"),
        ("Borough", "borough"),
        ("lpep_pickup_datetime", "lpep_pickup_datetime"),
        ("store_and_fwd_flag", "store_and_fwd_flag"),
        ("Pickup_Datetime", "pickup_datetime"),
        ("Pickup Datetime", "pickup_datetime"),
        ("HTTPServer", "http_server"),
    ],
)
def test_to_snake(raw, expected):
    assert to_snake(raw) == expected


@pytest.mark.parametrize(
    "raw, expected",
    [
        ("  Pickup--Datetime  ", "pickup_datetime"),
        ("HTTPServerResponse", "http_server_response"),
        ("RatecodeID2", "ratecode_id2"),
        ("a__b", "a_b"),
        ("A B-C", "a_b_c"),
    ],
)
def test_to_snake_normalizes_separators_and_acronyms(raw, expected):
    assert to_snake(raw) == expected


def test_snake_case_columns_renames_all_columns(spark):
    df = spark.createDataFrame([(1, "A")], ["VendorID", "PULocationID"])

    result = snake_case_columns(df)

    assert result.columns == ["vendor_id", "pu_location_id"]
    row = result.first()
    assert row.vendor_id == 1
    assert row.pu_location_id == "A"


def test_snake_case_columns_raises_on_collision(spark):
    df = spark.createDataFrame([(1, 2)], ["VendorID", "Vendor_ID"])

    with pytest.raises(ValueError, match="column name collisions"):
        snake_case_columns(df)
