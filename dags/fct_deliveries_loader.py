from logging import Logger
from lib import PgConnect


class FctDeliveriesLoader:
    def __init__(self, pg_dest: PgConnect, log: Logger) -> None:
        self.pg_dest = pg_dest
        self.log = log

    def load_deliveries(self):
        with self.pg_dest.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO dds.fct_deliveries (order_id, courier_id, rate, tip_sum, order_ts, delivery_ts)
                    SELECT 
                        d.order_id,
                        d.object_value::json ->> 'courier_id' AS courier_id,
                        (d.object_value::json ->> 'rate')::int AS rate,
                        COALESCE((d.object_value::json->>'tip_sum')::numeric, 0) AS tip_sum,
                        d.order_ts,
                        d.delivery_ts
                    FROM stg.deliveries_api AS d
                    JOIN dds.dm_orders o ON d.order_id = o.order_key
                    JOIN dds.dm_couriers c ON d.object_value::json ->> 'courier_id' = c.courier_id
                    ON CONFLICT (order_id) DO UPDATE
                    SET
                        courier_id = EXCLUDED.courier_id,
                        rate = EXCLUDED.rate,
                        tip_sum = EXCLUDED.tip_sum;
                    """
                )
                self.log.info(f"Loaded {cur.rowcount} rows into fct_deliveries")