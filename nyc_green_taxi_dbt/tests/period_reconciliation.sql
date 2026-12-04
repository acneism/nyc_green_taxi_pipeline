with p as (
    select
        sum(rows_count)                                  as total_rows,
        sum(rows_count) filter (where is_in_period)      as in_period_rows
    from {{ ref('mart_data_quality_period') }}
),

silver as (
    select count(*) as n from {{ source('silver', 'green_taxi') }}
),

stg as (
    select count(*) as n from {{ ref('stg_green_taxi') }}
)

select
    p.total_rows,
    silver.n         as silver_rows,
    p.in_period_rows,
    stg.n            as stg_rows
from p, silver, stg
where p.total_rows <> silver.n
   or p.in_period_rows <> stg.n