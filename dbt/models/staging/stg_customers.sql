WITH source AS (
    SELECT * FROM {{ source('raw', 'customers') }}
),

-- some customers were exported twice: keep one row per customer_id
deduplicated AS (
    SELECT *
    FROM source
    QUALIFY ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY customer_id) = 1
),

cleaned AS (
    SELECT
        customer_id,
        TRIM(first_name)            AS first_name,
        TRIM(last_name)             AS last_name,
        LOWER(TRIM(email))          AS email,
        {{ clean_city('city') }}    AS city,
        signup_date
    FROM deduplicated
)

SELECT * FROM cleaned