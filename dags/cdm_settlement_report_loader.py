from logging import Logger
from lib import PgConnect


class CdmSettlementReportLoader:
    def __init__(self, pg_dest: PgConnect, log: Logger) -> None:
        self.pg_dest = pg_dest
        self.log = log

    def load_report(self):
        with self.pg_dest.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO cdm.dm_settlement_report (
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
                        SUM(s.total_sum) AS orders_total_sum,
                        SUM(s.bonus_payment) AS orders_bonus_payment_sum,
                        SUM(s.bonus_grant) AS orders_bonus_granted_sum,
                        SUM(s.total_sum) * 0.25 AS order_processing_fee,
                        SUM(s.total_sum) - SUM(s.total_sum) * 0.25 - SUM(s.bonus_payment) AS restaurant_reward_sum
                    FROM dds.fct_product_sales s
                    JOIN dds.dm_orders o ON s.order_id = o.id
                    JOIN dds.dm_restaurants r ON o.restaurant_id = r.id
                    JOIN dds.dm_timestamps t ON o.timestamp_id = t.id
                    WHERE o.order_status = 'CLOSED'
                    GROUP BY 
                        r.restaurant_id, 
                        r.restaurant_name, 
                        t.date
                    ON CONFLICT (restaurant_id, settlement_date) DO UPDATE 
                    SET 
                        restaurant_name = EXCLUDED.restaurant_name,
                        orders_count = EXCLUDED.orders_count,
                        orders_total_sum = EXCLUDED.orders_total_sum,
                        orders_bonus_payment_sum = EXCLUDED.orders_bonus_payment_sum,
                        orders_bonus_granted_sum = EXCLUDED.orders_bonus_granted_sum,
                        order_processing_fee = EXCLUDED.order_processing_fee,
                        restaurant_reward_sum = EXCLUDED.restaurant_reward_sum;
                    """
                )
                self.log.info(f"Loaded {cur.rowcount} rows into dm_settlement_report.")