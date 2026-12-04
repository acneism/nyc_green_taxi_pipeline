with trips as (

    select
        g.* exclude (trip_type, ratecode_id, payment_type, vendor_id),

        cast(g.trip_type as integer) as trip_type,
        coalesce(t.trip_type_name, 'Unknown') as trip_type_name,

        cast(g.ratecode_id as integer) as ratecode_id,
        coalesce(r.ratecode_name, 'Unknown') as ratecode_name,

        cast(g.payment_type as integer) as payment_type,
        coalesce(p.payment_type_name, 'Unknown') as payment_type_name,

        cast(g.vendor_id as integer) as vendor_id,
        coalesce(v.vendor_name, 'Unknown') as vendor_name,

        epoch(g.dropoff_datetime - g.pickup_datetime) as trip_duration_seconds

    from {{ ref('stg_green_taxi') }} as g
    left join {{ ref('trip_types') }} as t
        on cast(g.trip_type as integer) = t.trip_type
    left join {{ ref('ratecodes') }} as r
        on cast(g.ratecode_id as integer) = r.ratecode_id
    left join {{ ref('payment_types') }} as p
        on cast(g.payment_type as integer) = p.payment_type
    left join {{ ref('vendors') }} as v
        on cast(g.vendor_id as integer) = v.vendor_id
),

flagged as (

    select
        *,
        coalesce(
            trip_duration_seconds <= 0 or trip_duration_seconds > 86400,
            true
        ) as is_invalid_duration
    from trips

)

select
    pickup_datetime,
    dropoff_datetime,
    passenger_count,
    trip_distance,
    fare_amount,
    extra,
    mta_tax,
    tip_amount,
    total_amount,
    pu_borough,
    pu_zone,
    do_borough,
    do_zone,
    trip_type_name,
    ratecode_name,
    payment_type_name,
    vendor_name,
    trip_duration_seconds

from flagged
