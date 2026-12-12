WITH source AS (
    SELECT * FROM {{ source('raw', 'restaurants') }}
),

cleaned AS (
    SELECT
        restaurant_id,
        TRIM(restaurant_name)       AS restaurant_name,
        {{ clean_city('city') }}    AS city,
        INITCAP(TRIM(cuisine))      AS cuisine,
        INITCAP(TRIM(plan))         AS plan,
        rating,
        opened_date,
        updated_at
    FROM source
)

SELECT * FROM cleaned