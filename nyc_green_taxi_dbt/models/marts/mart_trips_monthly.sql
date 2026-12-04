{{ config(materialized='table') }}

with monthly as (

    select
        date_trunc('month', pickup_date) as pickup_month,
        sum(trips_count)                 as trips_count,
        sum(total_revenue)               as total_revenue,
        sum(total_fare)                  as total_fare
    from {{ ref('mart_trips_by_time') }}
    group by 1

)

select
    pickup_month,
    trips_count,
    total_revenue,
    total_fare / nullif(trips_count, 0) as avg_fare,

    trips_count   / nullif(lag(trips_count)   over (order by pickup_month), 0) - 1 as trips_mom_pct,
    total_revenue / nullif(lag(total_revenue) over (order by pickup_month), 0) - 1 as revenue_mom_pct

from monthly
order by pickup_month