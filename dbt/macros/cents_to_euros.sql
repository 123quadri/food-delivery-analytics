{% macro cents_to_euros(column_name, decimals=2) %}
    ROUND({{ column_name }} / 100.0, {{ decimals }})
{% endmacro %}