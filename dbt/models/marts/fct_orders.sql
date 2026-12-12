-- Grain: one row per order (delivered and cancelled).
-- Incremental: after the first run, only orders newer than the latest one are processed.

{{ config(
    materialized='incremental',
    unique_key='order_id'
) }}

SELECT
    order_id,
    customer_id,
    restaurant_id,
    order_status,
    is_delivered,
    amount_eur,
    delivery_fee_eur,
    tip_eur,
    total_paid_eur,
    delivery_minutes,
    ordered_at,
    delivered_at,
    order_date,
    order_month,
    order_hour,
    order_weekday
FROM {{ ref('int_orders_enriched') }}

{% if is_incremental() %}
WHERE ordered_at > (SELECT MAX(ordered_at) FROM {{ this }})
{% endif %}