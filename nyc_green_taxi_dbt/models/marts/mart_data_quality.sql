{{ config(materialized='table') }}

with base as (

    select
        cast(pickup_datetime as date)             as pickup_date,
        coalesce(vendor_name, 'Unknown')          as vendor_name,

        total_amount,
        coalesce(fare_amount, 0) + coalesce(extra, 0)
            + coalesce(mta_tax, 0) + coalesce(tip_amount, 0) as components_sum,

        coalesce(trip_distance <= 0, false)                  as is_zero_distance,
        coalesce(trip_duration_seconds <= 0, false)          as is_bad_duration,
        coalesce(fare_amount <= 0, false)                    as is_bad_fare,
        coalesce(
            trip_duration_seconds > 0
            and trip_distance > 0
            and trip_distance / (trip_duration_seconds / 3600.0) > 80,
            false
        )                                                    as is_speeding,
        coalesce(total_amount < (
            coalesce(fare_amount, 0) + coalesce(extra, 0)
            + coalesce(mta_tax, 0) + coalesce(tip_amount, 0)
        ) - 0.01, false)                                     as is_amount_mismatch,
        coalesce(passenger_count, 0) = 0                     as is_zero_passengers

    from {{ ref('int_green_taxi_trips_enriched') }}

),

flagged as (

    select
        *,
        (is_zero_distance or is_bad_duration or is_bad_fare
         or is_speeding or is_amount_mismatch)               as is_anomaly
    from base

)

select
    pickup_date,
    vendor_name,

    count(*)                                          as trips_count,

    count(*) filter (where is_zero_distance)          as zero_distance_count,
    count(*) filter (where is_bad_duration)           as bad_duration_count,
    count(*) filter (where is_bad_fare)               as bad_fare_count,
    count(*) filter (where is_speeding)               as speeding_count,
    count(*) filter (where is_amount_mismatch)        as amount_mismatch_count,
    count(*) filter (where is_zero_passengers)        as zero_passengers_count,
    count(*) filter (where is_anomaly)                as anomaly_count,

    sum(total_amount - components_sum)                as total_other_amount,

    count(*) filter (where is_zero_distance)   / count(*) as zero_distance_share,
    count(*) filter (where is_bad_duration)    / count(*) as bad_duration_share,
    count(*) filter (where is_bad_fare)        / count(*) as bad_fare_share,
    count(*) filter (where is_speeding)        / count(*) as speeding_share,
    count(*) filter (where is_amount_mismatch) / count(*) as amount_mismatch_share,
    count(*) filter (where is_zero_passengers) / count(*) as zero_passengers_share,
    count(*) filter (where is_anomaly)         / count(*) as anomaly_share

from flagged
group by 1, 2