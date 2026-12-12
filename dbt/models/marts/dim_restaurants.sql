-- Grain: one row per restaurant, with summary stats for the dashboard.

WITH restaurants AS (
    SELECT * FROM {{ ref('stg_restaurants') }}
),

orders AS (
    SELECT * FROM {{ ref('int_orders_enriched') }}
),

restaurant_stats AS (
    SELECT
        restaurant_id,
        COUNT_IF(is_delivered)                  AS delivered_orders,
        COUNT_IF(NOT is_delivered)              AS cancelled_orders,
        SUM(IFF(is_delivered, amount_eur, 0))   AS revenue_eur,
        ROUND(AVG(delivery_minutes), 1)         AS avg_delivery_minutes
    FROM orders
    GROUP BY restaurant_id
)

SELECT
    r.restaurant_id,
    r.restaurant_name,
    r.city,
    r.cuisine,
    r.plan,
    r.rating,
    r.opened_date,
    COALESCE(s.delivered_orders, 0)  AS delivered_orders,
    COALESCE(s.cancelled_orders, 0)  AS cancelled_orders,
    COALESCE(s.revenue_eur, 0)       AS revenue_eur,
    s.avg_delivery_minutes
FROM restaurants r
LEFT JOIN restaurant_stats s
    ON r.restaurant_id = s.restaurant_id