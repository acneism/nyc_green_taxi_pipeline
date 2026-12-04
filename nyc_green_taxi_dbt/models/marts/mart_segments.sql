{{ config(materialized='table') }}

with base as (

    select
        date_trunc('month', pickup_datetime)           as pickup_month,

        coalesce(trip_type_name, 'Unknown')            as trip_type_name,
        coalesce(payment_type_name, 'Unknown')         as payment_type_name,
        coalesce(ratecode_name, 'Unknown')             as ratecode_name,
        coalesce(vendor_name, 'Unknown')               as vendor_name,

        case
            when passenger_count is null or passenger_count = 0 then '0) unknown/0'
            when passenger_count = 1                            then '1) 1 passenger'
            when passenger_count = 2                            then '2) 2 passengers'
            when passenger_count <= 4                           then '3) 3-4 passengers'
            else                                                     '4) 5+ passengers'
        end                                            as passenger_bucket,

        case
            when trip_distance is null or trip_distance <= 0 then '0) unknown/0'
            when trip_distance <  1                          then '1) 0-1 mi'
            when trip_distance <  3                          then '2) 1-3 mi'
            when trip_distance <  5                          then '3) 3-5 mi'
            when trip_distance < 10                          then '4) 5-10 mi'
            else                                                  '5) 10+ mi'
        end                                            as distance_bucket,

        case
            when trip_duration_seconds is null or trip_duration_seconds <= 0 then '0) invalid'
            when trip_duration_seconds <  300                                then '1) <5 min'
            when trip_duration_seconds <  900                                then '2) 5-15 min'
            when trip_duration_seconds < 1800                                then '3) 15-30 min'
            else                                                                  '4) 30+ min'
        end                                            as duration_bucket,

        coalesce(total_amount, 0)                      as total_amount,
        coalesce(trip_distance, 0)                     as trip_distance,
        trip_duration_seconds / 60.0                   as duration_min,

        coalesce({{ is_valid_trip() }}, false)         as is_valid_trip

    from {{ ref('int_green_taxi_trips_enriched') }}

),

keyed as (

    select pickup_month, 'trip_type'       as dimension_type, trip_type_name     as dimension_value, * exclude (pickup_month) from base
    union all
    select pickup_month, 'payment_type',                      payment_type_name,                      * exclude (pickup_month) from base
    union all
    select pickup_month, 'ratecode',                          ratecode_name,                          * exclude (pickup_month) from base
    union all
    select pickup_month, 'vendor',                            vendor_name,                            * exclude (pickup_month) from base
    union all
    select pickup_month, 'passengers',                        passenger_bucket,                       * exclude (pickup_month) from base
    union all
    select pickup_month, 'distance_bucket',                   distance_bucket,                        * exclude (pickup_month) from base
    union all
    select pickup_month, 'duration_bucket',                   duration_bucket,                        * exclude (pickup_month) from base

),

agg as (

    select
        pickup_month,
        dimension_type,
        dimension_value,

        count(*)                                          as trips_count,
        sum(total_amount)                                 as total_revenue,
        sum(trip_distance)                                as total_distance,

        count(*) filter (where is_valid_trip)             as valid_trips_count,
        count(*) filter (where not is_valid_trip)         as anomaly_trips_count,
        sum(duration_min)   filter (where is_valid_trip)  as total_duration_min,
        sum(trip_distance)  filter (where is_valid_trip)  as valid_distance

    from keyed
    group by 1, 2, 3

)

select
    pickup_month,
    dimension_type,
    dimension_value,

    trips_count,
    total_revenue,
    total_distance,
    valid_trips_count,
    anomaly_trips_count,
    total_duration_min,
    valid_distance,

    total_revenue  / nullif(trips_count, 0)               as avg_check,
    total_distance / nullif(trips_count, 0)               as avg_trip_distance,
    total_duration_min / nullif(valid_trips_count, 0)     as avg_duration_min,
    valid_distance / nullif(total_duration_min / 60.0, 0) as avg_speed_mph,

    anomaly_trips_count / nullif(trips_count, 0)          as anomaly_share,

    trips_count / sum(trips_count) over (
        partition by pickup_month, dimension_type
    )                                                     as share_of_month

from agg