{{ config(materialized='table') }}

with trips as (

    select
        date_trunc('hour', pickup_datetime) as pickup_hour_ts,

        total_amount,
        fare_amount,
        tip_amount,
        trip_distance,
        trip_duration_seconds / 60.0 as duration_min,

        (
            trip_duration_seconds > 0
            and trip_distance > 0
            and trip_distance / (trip_duration_seconds / 3600.0) <= 80
        ) as is_valid_trip

    from {{ ref('int_green_taxi_trips_enriched') }}

),

hourly as (

    select
        pickup_hour_ts,

        count(*)                                          as trips_count,
        count(*) filter (where is_valid_trip)             as valid_trips_count,

        sum(total_amount)                                 as total_revenue,
        sum(fare_amount)                                  as total_fare,
        sum(tip_amount)                                   as total_tip,
        sum(trip_distance)                                as total_distance,

        sum(duration_min)  filter (where is_valid_trip)   as total_duration_min,
        sum(trip_distance) filter (where is_valid_trip)   as valid_distance,
        sum(total_amount)  filter (where is_valid_trip)   as valid_revenue

    from trips
    group by 1

)

select
    pickup_hour_ts,
    cast(pickup_hour_ts as date)                          as pickup_date,
    year(pickup_hour_ts)                                  as pickup_year,
    month(pickup_hour_ts)                                 as pickup_month,
    week(pickup_hour_ts)                                  as pickup_week,
    hour(pickup_hour_ts)                                  as pickup_hour,
    isodow(pickup_hour_ts)                                as pickup_day_of_week,
    isodow(pickup_hour_ts) in (6, 7)                      as is_weekend,

    trips_count,
    valid_trips_count,

    total_revenue,
    total_fare,
    total_tip,
    total_distance,
    total_duration_min,
    valid_distance,
    valid_revenue,

    total_fare     / nullif(trips_count, 0)               as avg_fare,
    total_tip      / nullif(trips_count, 0)               as avg_tip,
    total_distance / nullif(trips_count, 0)               as avg_trip_distance,
    total_duration_min / nullif(valid_trips_count, 0)     as avg_duration_min,

    valid_distance / nullif(total_duration_min / 60.0, 0) as avg_speed_mph,

    valid_revenue / nullif(total_duration_min, 0)         as revenue_per_minute,
    valid_revenue / nullif(valid_distance, 0)             as revenue_per_mile

from hourly