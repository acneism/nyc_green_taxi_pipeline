with period as (
    select sum(rows_count) as total_rows,
           sum(rows_count) filter (where is_in_period) as in_period_rows
    from {{ ref('mart_data_quality_period') }}
),

silver as (
    select count(*) as n,
           count(*) filter (
               where pickup_year is distinct from year(lpep_pickup_datetime)
                  or pickup_month is distinct from month(lpep_pickup_datetime)
           ) as wrong_partition
    from {{ source('silver', 'green_taxi') }}
),

stg as (
    select count(*) as n from {{ ref('stg_green_taxi') }}
)

select period.*, silver.n as silver_rows, silver.wrong_partition, stg.n as stg_rows
from period, silver, stg
where silver.n = 0 or silver.wrong_partition > 0
   or period.total_rows is distinct from silver.n
   or period.in_period_rows is distinct from silver.n
   or stg.n <> silver.n
