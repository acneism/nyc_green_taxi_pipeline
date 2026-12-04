{{ config(materialized='table') }}

select
    date_trunc('month', lpep_pickup_datetime)            as pickup_month,
    lpep_pickup_datetime >= '2023-01-01'
        and lpep_pickup_datetime < '2025-01-01'          as is_in_period,
    count(*)                                             as rows_count
from {{ source('silver', 'green_taxi') }}
group by 1, 2
order by 1