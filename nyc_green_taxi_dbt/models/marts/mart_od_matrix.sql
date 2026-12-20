{{ config(materialized='table') }}

with trips as (

    select
        coalesce(pu_borough, 'Unknown') as pu_borough,
        coalesce(pu_zone, 'Unknown')    as pu_zone,
        coalesce(do_borough, 'Unknown') as do_borough,
        coalesce(do_zone, 'Unknown')    as do_zone,
        pu_location_id,
        do_location_id,
        total_amount,
        trip_distance,
        trip_duration_seconds,
        {{ is_valid_trip() }}           as is_valid_trip
    from {{ ref('int_green_taxi_trips_enriched') }}

),

pairs as (

    select
        pu_borough,
        pu_zone,
        do_borough,
        do_zone,
        pu_location_id,
        do_location_id,

        count(*)                                                       as trips_count,
        sum(total_amount)                                              as total_revenue,
        avg(total_amount)                                              as avg_total_amount,
        avg(trip_distance)                                             as avg_trip_distance,
        avg(trip_duration_seconds / 60.0) filter (where is_valid_trip) as avg_duration_min

    from trips
    group by 1, 2, 3, 4, 5, 6

)

select
    *,
    {{ is_intra_borough() }}                                  as is_intra_borough,
    (is_intra_borough and pu_location_id = do_location_id
     and pu_zone not in ('Unknown', 'N/A', 'Outside of NYC')) as is_same_zone,

    trips_count / sum(trips_count) over ()                    as share_of_total,
    rank() over (order by trips_count desc)                   as route_rank,
    rank() over (partition by pu_location_id
                 order by trips_count desc)                   as route_rank_from_zone

from pairs