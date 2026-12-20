select 'by_time: valid_trips_count > trips_count' as failed_check,
       cast(pickup_hour_ts as varchar)            as row_key
from {{ ref('mart_trips_by_time') }}
where valid_trips_count > trips_count

union all

select 'zone_stats: net_flow <> dropoffs - pickups',
       borough || ' / ' || zone
from {{ ref('mart_zone_stats') }}
where net_flow <> dropoffs - pickups

union all

select 'zone_stats: sum(net_flow) <> 0', 'total'
from {{ ref('mart_zone_stats') }}
having sum(net_flow) <> 0

union all

select 'data_quality: anomaly_count inconsistent',
       cast(pickup_date as varchar) || ' / ' || vendor_name
from {{ ref('mart_data_quality') }}
where anomaly_count > trips_count
   or anomaly_count < greatest(
        zero_distance_count, bad_duration_count, bad_fare_count,
        speeding_count, amount_mismatch_count, zero_passengers_count
   )
   or anomaly_count > zero_distance_count + bad_duration_count + bad_fare_count
                      + speeding_count + amount_mismatch_count + zero_passengers_count

union all

select 'kpi_daily: card_share + cash_share > 1',
       cast(pickup_date as varchar)
from {{ ref('mart_kpi_daily') }}
where card_share + cash_share > 1 + 1e-9

union all

select 'revenue: component shares do not sum to 1',
       cast(pickup_date as varchar) || ' / ' || payment_type_name
           || ' / ' || ratecode_name || ' / ' || vendor_name
from {{ ref('mart_revenue') }}
where total_revenue <> 0
  and abs(fare_share + extra_share + mta_tax_share + tip_share + other_share - 1) > 1e-6