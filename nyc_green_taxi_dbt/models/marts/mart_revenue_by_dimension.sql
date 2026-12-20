{{ config(materialized='table') }}

with base as (

    select
        pu_location_id,
        coalesce(pu_borough, 'Unknown')            as pu_borough,
        coalesce(pu_zone, 'Unknown')               as pu_zone,
        hour(pickup_datetime)                      as pickup_hour,

        case
            when trip_distance is null then '0) unknown'
            when trip_distance <  1    then '1) 0-1 mi'
            when trip_distance <  3    then '2) 1-3 mi'
            when trip_distance <  5    then '3) 3-5 mi'
            when trip_distance < 10    then '4) 5-10 mi'
            else                            '5) 10+ mi'
        end                                        as distance_bucket,

        coalesce(fare_amount, 0)                   as fare_amount,
        coalesce(tip_amount, 0)                    as tip_amount,
        coalesce(total_amount, 0)                  as total_amount,
        trip_distance,

        (payment_type_name = 'Credit card' and fare_amount > 0) as is_tip_eligible,
        {{ is_valid_trip() }}                      as is_valid_trip

    from {{ ref('int_green_taxi_trips_enriched') }}

),

keyed as (

    select 'zone' as dimension_type,
           pu_borough || ' / ' || pu_zone || ' [' || pu_location_id || ']' as dimension_value,
           *
    from base

    union all

    select 'hour',
           lpad(cast(pickup_hour as varchar), 2, '0'),
           *
    from base

    union all

    select 'distance_bucket',
           distance_bucket,
           *
    from base

)

select
    dimension_type,
    dimension_value,

    count(*)                                              as trips_count,
    sum(total_amount)                                     as total_revenue,
    sum(tip_amount)                                       as total_tip,
    avg(total_amount)                                     as avg_check,

    sum(tip_amount)  filter (where is_tip_eligible)
      / nullif(sum(fare_amount) filter (where is_tip_eligible), 0)
                                                          as tip_rate_card,
    sum(tip_amount) / nullif(sum(total_amount), 0)        as tip_share_of_revenue,

    count(*) filter (where is_valid_trip)                 as valid_trips_count,
    sum(total_amount) filter (where is_valid_trip)
      / nullif(sum(trip_distance) filter (where is_valid_trip), 0)
                                                          as revenue_per_mile,
    sum(fare_amount) filter (where is_valid_trip)
      / nullif(sum(trip_distance) filter (where is_valid_trip), 0)
                                                          as fare_per_mile

from keyed
group by 1, 2