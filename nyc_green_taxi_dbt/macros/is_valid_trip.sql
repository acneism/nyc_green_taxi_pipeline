{% macro is_bad_duration() %}
coalesce(trip_duration_seconds <= 0 or trip_duration_seconds > 86400, true)
{% endmacro %}

{% macro is_speeding() %}
{# Compare miles, not rounded hours: 9.4 mi in 423 s is exactly 80 mph. #}
coalesce(
    trip_duration_seconds > 0
    and trip_distance > 80.0 * trip_duration_seconds / 3600.0,
    false
)
{% endmacro %}

{% macro is_valid_trip() %}
(
    not {{ is_bad_duration() }}
    and coalesce(trip_distance > 0, false)
    and not {{ is_speeding() }}
)
{% endmacro %}
