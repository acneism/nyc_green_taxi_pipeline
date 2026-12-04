{{ config(materialized='table') }}

with base as (

    select
        cast(pickup_datetime as date)             as pickup_date,
        coalesce(payment_type_name, 'Unknown')    as payment_type_name,
        coalesce(ratecode_name, 'Unknown')        as ratecode_name,
        coalesce(vendor_name, 'Unknown')          as vendor_name,

        coalesce(fare_amount, 0)                  as fare_amount,
        coalesce(extra, 0)                        as extra,
        coalesce(mta_tax, 0)                      as mta_tax,
        coalesce(tip_amount, 0)                   as tip_amount,
        coalesce(total_amount, 0)                 as total_amount,

        (payment_type_name = 'Credit card' and fare_amount > 0) as is_tip_eligible

    from {{ ref('int_green_taxi_trips_enriched') }}

),

agg as (

    select
        pickup_date,
        payment_type_name,
        ratecode_name,
        vendor_name,

        count(*)                                   as trips_count,

        sum(fare_amount)                           as total_fare,
        sum(extra)                                 as total_extra,
        sum(mta_tax)                               as total_mta_tax,
        sum(tip_amount)                            as total_tip,
        sum(total_amount)                          as total_revenue,
        sum(total_amount - fare_amount - extra - mta_tax - tip_amount)
                                                   as total_other,

        count(*) filter (where is_tip_eligible)            as tip_eligible_trips,
        sum(fare_amount) filter (where is_tip_eligible)    as tip_eligible_fare,
        sum(tip_amount)  filter (where is_tip_eligible)    as tip_eligible_tip

    from base
    group by 1, 2, 3, 4

)

select
    *,

    total_revenue / nullif(trips_count, 0)         as avg_check,
    total_fare    / nullif(trips_count, 0)         as avg_fare,

    total_fare    / nullif(total_revenue, 0)       as fare_share,
    total_extra   / nullif(total_revenue, 0)       as extra_share,
    total_mta_tax / nullif(total_revenue, 0)       as mta_tax_share,
    total_tip     / nullif(total_revenue, 0)       as tip_share,
    total_other   / nullif(total_revenue, 0)       as other_share,

    tip_eligible_tip / nullif(tip_eligible_fare, 0) as tip_rate_card

from agg