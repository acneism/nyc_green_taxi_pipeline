with calendar as (
    select day::date as pickup_date
    from generate_series(date '2023-01-01', date '2024-12-31', interval 1 day) as d(day)
)

select pickup_date
from calendar
anti join {{ ref('mart_trips_daily') }} using (pickup_date)
