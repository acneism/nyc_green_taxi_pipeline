{{ config(materialized='table') }}

with daily as (

    select
        pickup_date,
        sum(trips_count)        as trips_count,
        sum(total_revenue)      as total_revenue,
        sum(total_fare)         as total_fare,
        sum(total_tip)          as total_tip
    from {{ ref('mart_trips_by_time') }}
    group by 1

)

select
    pickup_date,
    trips_count,
    total_revenue,
    total_fare / nullif(trips_count, 0)  as avg_fare,
    total_tip  / nullif(trips_count, 0)  as avg_tip,

    avg(trips_count) over (
        order by pickup_date
        rows between 6 preceding and current row
    ) as trips_ma7,

    avg(total_revenue) over (
        order by pickup_date
        rows between 6 preceding and current row
    ) as revenue_ma7,

    trips_count / nullif(lag(trips_count, 7) over (order by pickup_date), 0) - 1
        as trips_wow_pct

from daily
order by pickup_date