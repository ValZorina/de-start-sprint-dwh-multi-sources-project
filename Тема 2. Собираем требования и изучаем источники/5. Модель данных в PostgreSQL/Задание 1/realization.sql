WITH pp AS(
    SELECT event_value::json->>'product_payments' AS product_payments
    FROM outbox
)
SELECT DISTINCT json_array_elements(product_payments::json)->>'product_name' AS product_name
FROM pp
WHERE product_payments IS NOT NULL;
