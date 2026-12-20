select pu_borough, pu_zone, do_borough, do_zone
from {{ ref('mart_od_matrix') }}
where (is_intra_borough and (pu_borough <> do_borough or pu_borough in ('Unknown', 'N/A')))
   or (is_same_zone and (
       not is_intra_borough or pu_location_id <> do_location_id
       or pu_zone <> do_zone or pu_zone in ('Unknown', 'N/A', 'Outside of NYC')
   ))

union all

select pu_borough, null, do_borough, null
from {{ ref('mart_borough_od') }}
where is_intra_borough and (pu_borough <> do_borough or pu_borough in ('Unknown', 'N/A'))
