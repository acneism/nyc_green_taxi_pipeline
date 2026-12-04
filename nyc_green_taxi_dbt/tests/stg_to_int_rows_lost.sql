{{ config(severity='warn') }}

select
    s.n       as stg_rows,
    i.n       as int_rows,
    s.n - i.n as lost_rows
from (select count(*) as n from {{ ref('stg_green_taxi') }}) s,
     (select count(*) as n from {{ ref('int_green_taxi_trips_enriched') }}) i
where s.n <> i.n