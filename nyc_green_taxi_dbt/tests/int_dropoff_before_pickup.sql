{{ config(severity='warn') }}

select count(*) as bad_rows
from {{ ref('int_green_taxi_trips_enriched') }}
where dropoff_datetime < pickup_datetime
having count(*) > 0