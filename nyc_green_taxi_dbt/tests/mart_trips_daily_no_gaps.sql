{{ config(severity='warn') }}

select
    min(pickup_date)                                          as first_day,
    max(pickup_date)                                          as last_day,
    count(*)                                                  as days_present,
    datediff('day', min(pickup_date), max(pickup_date)) + 1   as days_expected
from {{ ref('mart_trips_daily') }}
having count(*) <> datediff('day', min(pickup_date), max(pickup_date)) + 1