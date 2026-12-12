-- Orders joined with restaurant details, plus calculated columns.
-- Used by fct_orders, dim_customers and dim_restaurants (ephemeral: no table in Snowflake).

WITH orders AS (
    SELECT * FROM {{ ref('stg_orders') }}
),

restaurants AS (
    SELECT * FROM {{ ref('stg_restaurants') }}
),

enriched AS (
    SELECT
        o.order_id,
        o.customer_id,
        o.restaurant_id,
        r.cuisine,
        o.order_status,
        o.order_status = 'delivered'                          AS is_delivered,

        o.amount_eur,
        o.delivery_fee_eur,
        o.tip_eur,
        -- business rule: cancelled orders are not paid
        IFF(o.order_status = 'delivered',
            o.amount_eur + o.delivery_fee_eur + o.tip_eur, 0) AS total_paid_eur,

        ROUND(DATEDIFF('second', o.ordered_at, o.delivered_at) / 60, 1) AS delivery_minutes,

        o.ordered_at,
        o.delivered_at,
        o.ordered_at::DATE                                    AS order_date,
        DATE_TRUNC('month', o.ordered_at)::DATE               AS order_month,
        HOUR(o.ordered_at)                                    AS order_hour,
        DAYNAME(o.ordered_at)                                 AS order_weekday
    FROM orders o
    LEFT JOIN restaurants r
        ON o.restaurant_id = r.restaurant_id
)

SELECT * FROM enriched