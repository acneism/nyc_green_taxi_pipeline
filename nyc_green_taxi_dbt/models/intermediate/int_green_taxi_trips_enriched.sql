select
    g.pickup_datetime,
    g.dropoff_datetime,
    g.passenger_count,
    g.trip_distance,
    g.fare_amount,
    g.extra,
    g.mta_tax,
    g.tip_amount,
    g.total_amount,
    g.pu_location_id,
    g.pu_borough,
    g.pu_zone,
    g.do_location_id,
    g.do_borough,
    g.do_zone,
    coalesce(t.trip_type_name, 'Unknown') as trip_type_name,
    coalesce(r.ratecode_name, 'Unknown') as ratecode_name,
    coalesce(p.payment_type_name, 'Unknown') as payment_type_name,
    coalesce(v.vendor_name, 'Unknown') as vendor_name,
    epoch(g.dropoff_datetime - g.pickup_datetime) as trip_duration_seconds
from {{ ref('stg_green_taxi') }} as g
left join {{ ref('trip_types') }} as t on g.trip_type = t.trip_type
left join {{ ref('ratecodes') }} as r on g.ratecode_id = r.ratecode_id
left join {{ ref('payment_types') }} as p on g.payment_type = p.payment_type
left join {{ ref('vendors') }} as v on g.vendor_id = v.vendor_id
