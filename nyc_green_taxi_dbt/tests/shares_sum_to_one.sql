select 'od_matrix.share_of_total' as failed_check,
       cast(null as varchar)      as grp,
       sum(share_of_total)        as total
from {{ ref('mart_od_matrix') }}
having abs(sum(share_of_total) - 1) > 1e-6

union all

select 'borough_od.share_of_total',
       cast(null as varchar),
       sum(share_of_total)
from {{ ref('mart_borough_od') }}
having abs(sum(share_of_total) - 1) > 1e-6

union all

select 'borough_od.share_of_pu_borough',
       pu_borough,
       sum(share_of_pu_borough)
from {{ ref('mart_borough_od') }}
group by pu_borough
having abs(sum(share_of_pu_borough) - 1) > 1e-6

union all

select 'segments.share_of_month',
       cast(pickup_month as varchar) || ' / ' || dimension_type,
       sum(share_of_month)
from {{ ref('mart_segments') }}
group by pickup_month, dimension_type
having abs(sum(share_of_month) - 1) > 1e-6