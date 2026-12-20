{{ config(materialized='table') }}

with trips as (

    select
        cast(pickup_datetime as date)             as pickup_date,
        pu_location_id,
        coalesce(pu_borough, 'Unknown')           as pu_borough,
        coalesce(pu_zone, 'Unknown')              as pu_zone,

        coalesce(total_amount, 0)                 as total_amount,
        coalesce(fare_amount, 0)                  as fare_amount,
        coalesce(tip_amount, 0)                   as tip_amount,
        trip_distance,
        trip_duration_seconds,
        payment_type_name,

        (payment_type_name = 'Credit card' and fare_amount > 0) as is_tip_eligible,
        {{ is_valid_trip() }}                                   as is_valid_trip

    from {{ ref('int_green_taxi_trips_enriched') }}

),

daily as (

    select
        pickup_date,
        count(*)                                                   as trips,
        sum(total_amount)                                          as revenue,
        sum(fare_amount)                                           as total_fare,

        count(*) filter (where payment_type_name = 'Credit card')  as card_trips,
        count(*) filter (where payment_type_name = 'Cash')         as cash_trips,

        sum(tip_amount)  filter (where is_tip_eligible)            as card_tip,
        sum(fare_amount) filter (where is_tip_eligible)            as card_fare,

        sum(trip_distance)         filter (where is_valid_trip)    as valid_distance,
        sum(trip_duration_seconds) filter (where is_valid_trip)    as valid_duration_sec

    from trips
    group by 1

),

zone_day as (

    select
        pickup_date,
        pu_borough,
        pu_zone,
        pu_location_id,
        count(*) as zone_trips,
        row_number() over (
            partition by pickup_date
            order by count(*) desc, pu_location_id
        ) as rn
    from trips
    group by 1, 2, 3, 4

)

select
    d.pickup_date,
    d.trips,
    d.revenue,
    d.revenue    / nullif(d.trips, 0)                       as avg_check,
    d.total_fare / nullif(d.trips, 0)                       as avg_fare,

    d.card_tip / nullif(d.card_fare, 0)                     as avg_tip_rate,

    round(d.valid_distance / nullif(d.valid_duration_sec / 3600.0, 0), 10) as avg_speed_mph,

    d.card_trips / nullif(d.trips, 0)                       as card_share,
    d.cash_trips / nullif(d.trips, 0)                       as cash_share,

    z.pu_location_id                                        as top_pu_location_id,
    z.pu_zone                                               as top_pu_zone,
    z.pu_borough                                            as top_pu_borough,
    z.zone_trips                                            as top_pu_zone_trips

from daily d
left join zone_day z
    on d.pickup_date = z.pickup_date
   and z.rn = 1
order by d.pickup_date