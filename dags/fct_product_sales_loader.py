from logging import Logger
from lib import PgConnect


class FctProductSalesLoader:
    def __init__(self, pg_dest: PgConnect, log: Logger) -> None:
        self.pg_dest = pg_dest
        self.log = log

    def load_sales(self):
        with self.pg_dest.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO dds.fct_product_sales (product_id, order_id, count, price, total_sum, bonus_payment, bonus_grant)
                    SELECT 
                        p.id AS product_id,
                        o.id AS order_id,
                        (item->>'quantity')::int AS count,
                        (item->>'price')::numeric AS price,
                        ((item->>'quantity')::int * (item->>'price')::numeric) AS total_sum,
                        COALESCE((e.event_value::json->>'bonus_payment')::numeric, 0) AS bonus_payment,
                        COALESCE((e.event_value::json->>'bonus_grant')::numeric, 0) AS bonus_grant
                    FROM stg.ordersystem_orders stg_o
                    JOIN dds.dm_orders o ON stg_o.object_value::json->>'_id' = o.order_key
                    CROSS JOIN LATERAL json_array_elements(stg_o.object_value::json->'order_items') item
                    JOIN dds.dm_products p ON item->>'id' = p.product_id AND p.restaurant_id = o.restaurant_id
                    LEFT JOIN stg.bonussystem_events e ON e.event_type = 'bonus_transaction' AND e.event_value::json->>'order_id' = o.order_key
                    WHERE NOT EXISTS (
                        SELECT 1 FROM dds.fct_product_sales f 
                        WHERE f.order_id = o.id AND f.product_id = p.id
                    );
                    """
                )
                self.log.info(f"Loaded {cur.rowcount} rows into fct_product_sales.")