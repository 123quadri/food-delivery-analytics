WITH source AS (
    SELECT * FROM {{ source('raw', 'orders') }}
),

-- remove test orders created by the app team
without_tests AS (
    SELECT *
    FROM source
    WHERE UPPER(TRIM(order_status)) != 'TEST'
),

-- the export job sometimes writes the same order twice
deduplicated AS (
    SELECT *
    FROM without_tests
    QUALIFY ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY order_id) = 1
),

cleaned AS (
    SELECT
        order_id,
        customer_id,
        restaurant_id,
        LOWER(TRIM(order_status))                       AS order_status,
        {{ cents_to_euros('amount_cents') }}            AS amount_eur,
        {{ cents_to_euros('delivery_fee_cents') }}      AS delivery_fee_eur,
        {{ cents_to_euros('COALESCE(tip_cents, 0)') }}  AS tip_eur,
        CONVERT_TIMEZONE('UTC', 'Europe/Berlin', created_at_utc)   AS ordered_at,
        CONVERT_TIMEZONE('UTC', 'Europe/Berlin', delivered_at_utc) AS delivered_at
    FROM deduplicated
)

SELECT * FROM cleaned