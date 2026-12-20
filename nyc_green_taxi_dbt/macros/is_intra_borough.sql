{% macro is_intra_borough() %}
{# TLC 264 and 265 are catch-all locations, not known boroughs. #}
(
    coalesce(pu_borough, 'Unknown') = coalesce(do_borough, 'Unknown')
    and coalesce(pu_borough, 'Unknown') not in ('Unknown', 'N/A')
)
{% endmacro %}
