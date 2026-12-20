with src as (
    select count(*) as n, sum(total_amount) as rev
    from {{ ref('int_green_taxi_trips_enriched') }}
),

marts as (
    select 'mart_trips_by_time' as model, sum(trips_count) as n, sum(total_revenue) as rev
    from {{ ref('mart_trips_by_time') }}

    union all
    select 'mart_trips_daily', sum(trips_count), sum(total_revenue)
    from {{ ref('mart_trips_daily') }}

    union all
    select 'mart_trips_monthly', sum(trips_count), sum(total_revenue)
    from {{ ref('mart_trips_monthly') }}

    union all
    select 'mart_zone_stats (pickups)', sum(pickups), sum(pickup_revenue)
    from {{ ref('mart_zone_stats') }}

    union all
    select 'mart_zone_stats (dropoffs)', sum(dropoffs), sum(dropoff_revenue)
    from {{ ref('mart_zone_stats') }}

    union all
    select 'mart_od_matrix', sum(trips_count), sum(total_revenue)
    from {{ ref('mart_od_matrix') }}

    union all
    select 'mart_borough_od', sum(trips_count), sum(total_revenue)
    from {{ ref('mart_borough_od') }}

    union all
    select 'mart_revenue', sum(trips_count), sum(total_revenue)
    from {{ ref('mart_revenue') }}

    union all
    select 'mart_kpi_daily', sum(trips), sum(revenue)
    from {{ ref('mart_kpi_daily') }}

    union all
    select 'mart_data_quality', sum(trips_count), cast(null as decimal(38, 2))
    from {{ ref('mart_data_quality') }}

    union all
    select 'mart_revenue_by_dimension / ' || dimension_type, sum(trips_count), sum(total_revenue)
    from {{ ref('mart_revenue_by_dimension') }}
    group by dimension_type

    union all
    select 'mart_segments / ' || dimension_type, sum(trips_count), sum(total_revenue)
    from {{ ref('mart_segments') }}
    group by dimension_type
)

select
    m.model,
    m.n   as mart_trips,
    s.n   as int_trips,
    m.rev as mart_revenue,
    s.rev as int_revenue
from marts m
cross join src s
where m.n is distinct from s.n
   or (m.model <> 'mart_data_quality' and m.rev is distinct from s.rev)