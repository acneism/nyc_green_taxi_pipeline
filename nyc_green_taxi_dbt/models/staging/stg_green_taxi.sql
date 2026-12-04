select
    vendor_id,

    lpep_pickup_datetime AS pickup_datetime,
    lpep_dropoff_datetime AS dropoff_datetime,

    ratecode_id,
    pu_location_id,
    do_location_id,

    passenger_count,
    trip_distance,

    fare_amount,
    extra,
    mta_tax,
    tip_amount,
    tolls_amount,
    congestion_surcharge,
    total_amount,

    payment_type,
    trip_type,

    pu_borough,
    pu_zone,

    do_borough,
    do_zone

from {{ source('silver', 'green_taxi') }}

where pickup_datetime >= '2023-01-01'
  and pickup_datetime <  '2025-01-01'