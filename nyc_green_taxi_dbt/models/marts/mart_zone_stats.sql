{{ config(materialized='table') }}

with pickups as (

    select
        pu_location_id                  as location_id,
        coalesce(pu_borough, 'Unknown') as borough,
        coalesce(pu_zone, 'Unknown')    as zone,
        count(*)                        as pickups,
        sum(total_amount)               as pickup_revenue
    from {{ ref('int_green_taxi_trips_enriched') }}
    group by 1, 2, 3

),

dropoffs as (

    select
        do_location_id                  as location_id,
        coalesce(do_borough, 'Unknown') as borough,
        coalesce(do_zone, 'Unknown')    as zone,
        count(*)                        as dropoffs,
        sum(total_amount)               as dropoff_revenue
    from {{ ref('int_green_taxi_trips_enriched') }}
    group by 1, 2, 3

),

joined as (

    select
        coalesce(p.location_id, d.location_id) as location_id,
        coalesce(p.borough, d.borough)        as borough,
        coalesce(p.zone, d.zone)              as zone,
        coalesce(p.pickups, 0)                as pickups,
        coalesce(d.dropoffs, 0)               as dropoffs,
        coalesce(p.pickup_revenue, 0)         as pickup_revenue,
        coalesce(d.dropoff_revenue, 0)        as dropoff_revenue
    from pickups p
    full outer join dropoffs d
        on p.location_id = d.location_id

),

flows as (

    select
        *,
        dropoffs - pickups                                        as net_flow,
        (dropoffs - pickups) / nullif(pickups + dropoffs, 0.0)    as net_flow_ratio
    from joined

)

select
    location_id,
    borough,
    zone,
    pickups,
    dropoffs,
    pickup_revenue,
    dropoff_revenue,
    net_flow,
    net_flow_ratio,

    case
        when net_flow > 0 then 'receiver'
        when net_flow < 0 then 'donor'
        else 'balanced'
    end as zone_role,

    rank() over (order by pickups desc)                           as pickup_rank,
    rank() over (order by dropoffs desc)                          as dropoff_rank,
    rank() over (order by pickup_revenue desc)                    as pickup_revenue_rank,
    rank() over (partition by borough order by pickups desc)      as pickup_rank_in_borough

from flows