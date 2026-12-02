SELECT
    current_timestamp AS test_timestamp,
    'test_01' AS test_name,
    NOT EXISTS (
        SELECT 1
        FROM public_test.dm_settlement_report_actual AS actual
        FULL JOIN public_test.dm_settlement_report_expected AS expected 
            ON actual.restaurant_id = expected.restaurant_id AND actual.settlement_year = expected.settlement_year AND actual.settlement_month = expected.settlement_month
        WHERE 
            actual.id IS NULL
            OR expected.id IS NULL
            OR actual.restaurant_name != expected.restaurant_name
            OR actual.orders_count != expected.orders_count
            OR actual.orders_total_sum != expected.orders_total_sum
            OR actual.orders_bonus_payment_sum != expected.orders_bonus_payment_sum
            OR actual.orders_bonus_granted_sum != expected.orders_bonus_granted_sum
            OR actual.order_processing_fee != expected.order_processing_fee
            OR actual.restaurant_reward_sum != expected.restaurant_reward_sum
    ) AS test_results;