-- Grain: one row per customer, with lifetime stats for the dashboard.

WITH customers AS (
    SELECT * FROM {{ ref('stg_customers') }}
),

delivered_orders AS (
    SELECT * FROM {{ ref('int_orders_enriched') }}
    WHERE is_delivered
),

customer_stats AS (
    SELECT
        customer_id,
        COUNT(*)              AS total_orders,
        SUM(total_paid_eur)   AS lifetime_value_eur,
        MIN(order_date)       AS first_order_date,
        MAX(order_date)       AS last_order_date,
        MODE(cuisine)         AS favourite_cuisine
    FROM delivered_orders
    GROUP BY customer_id
)

SELECT
    c.customer_id,
    c.first_name,
    c.last_name,
    c.first_name || ' ' || c.last_name   AS full_name,
    c.email,
    COALESCE(c.city, 'Unknown')          AS city,
    c.signup_date,
    COALESCE(s.total_orders, 0)          AS total_orders,
    COALESCE(s.lifetime_value_eur, 0)    AS lifetime_value_eur,
    s.first_order_date,
    s.last_order_date,
    s.favourite_cuisine
FROM customers c
LEFT JOIN customer_stats s
    ON c.customer_id = s.customer_id