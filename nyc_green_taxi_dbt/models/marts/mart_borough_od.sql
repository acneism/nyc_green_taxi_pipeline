{{ config(materialized='table') }}

select
    coalesce(pu_borough, 'Unknown')                      as pu_borough,
    coalesce(do_borough, 'Unknown')                      as do_borough,
    coalesce(pu_borough, 'Unknown') = coalesce(do_borough, 'Unknown')
                                                         as is_intra_borough,

    count(*)                                             as trips_count,
    sum(total_amount)                                    as total_revenue,
    avg(total_amount)                                    as avg_total_amount,
    avg(trip_distance)                                   as avg_trip_distance,
    avg(trip_duration_seconds / 60.0)
        filter (where {{ is_valid_trip() }})             as avg_duration_min,

    count(*) / sum(count(*)) over ()                     as share_of_total,
    count(*) / sum(count(*)) over (
        partition by coalesce(pu_borough, 'Unknown')
    )                                                    as share_of_pu_borough

from {{ ref('int_green_taxi_trips_enriched') }}
group by 1, 2