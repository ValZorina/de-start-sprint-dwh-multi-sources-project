INSERT INTO cdm.dm_settlement_report(
    restaurant_id,
    restaurant_name,
    settlement_date,
    orders_count,
    orders_total_sum,
    orders_bonus_payment_sum,
    orders_bonus_granted_sum,
    order_processing_fee,
    restaurant_reward_sum
)
SELECT
    r.restaurant_id,
    r.restaurant_name,
    t.date AS settlement_date,
    COUNT(DISTINCT o.id) AS orders_count,
    SUM(fps.total_sum) AS orders_total_sum,
    SUM(fps.bonus_payment) AS orders_bonus_payment_sum,
    SUM(fps.bonus_grant) AS orders_bonus_granted_sum,
    SUM(fps.total_sum) * 0.25 AS order_processing_fee,
    SUM(fps.total_sum) - SUM(fps.total_sum) * 0.25 - SUM(fps.bonus_payment) AS restaurant_reward_sum
FROM dds.dm_orders AS o
JOIN dds.dm_restaurants AS r ON o.restaurant_id = r.id
JOIN dds.dm_timestamps AS t ON o.timestamp_id = t.id
JOIN dds.fct_product_sales AS fps ON o.id = fps.order_id
WHERE o.order_status = 'CLOSED'
GROUP BY r.restaurant_id, r.restaurant_name, t.date
ON CONFLICT (restaurant_id, settlement_date) DO UPDATE SET
    orders_count = EXCLUDED.orders_count,
    orders_total_sum = EXCLUDED.orders_total_sum,
    orders_bonus_payment_sum = EXCLUDED.orders_bonus_payment_sum,
    orders_bonus_granted_sum = EXCLUDED.orders_bonus_granted_sum,
    order_processing_fee = EXCLUDED.order_processing_fee,
    restaurant_reward_sum = EXCLUDED.restaurant_reward_sum;

