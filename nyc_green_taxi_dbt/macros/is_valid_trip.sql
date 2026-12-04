{% macro is_valid_trip() %}
(
    trip_duration_seconds > 0
    and trip_distance > 0
    and trip_distance / (trip_duration_seconds / 3600.0) <= 80
)
{% endmacro %}