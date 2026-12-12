{% macro clean_city(column_name) %}
    CASE LOWER(TRIM({{ column_name }}))
        WHEN 'berlin'            THEN 'Berlin'
        WHEN 'hamburg'           THEN 'Hamburg'
        WHEN 'frankfurt'         THEN 'Frankfurt'
        WHEN 'frankfurt am main' THEN 'Frankfurt'
        WHEN 'munich'            THEN 'Munich'
        WHEN 'münchen'           THEN 'Munich'
        WHEN 'cologne'           THEN 'Cologne'
        WHEN 'köln'              THEN 'Cologne'
        ELSE INITCAP(TRIM({{ column_name }}))
    END
{% endmacro %}