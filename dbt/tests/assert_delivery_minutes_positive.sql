-- Singular test: fails if any delivered order has zero or negative delivery time.
-- A test passes when this query returns 0 rows.

SELECT order_id, delivery_minutes
FROM {{ ref('fct_orders') }}
WHERE is_delivered
  AND (delivery_minutes IS NULL OR delivery_minutes <= 0)