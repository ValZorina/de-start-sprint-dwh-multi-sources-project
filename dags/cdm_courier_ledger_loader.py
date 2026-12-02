from logging import Logger
from lib import PgConnect


class CdmCourierLedgerLoader:
    def __init__(self, pg_dest: PgConnect, log: Logger) -> None:
        self.pg_dest = pg_dest
        self.log = log

    def load_ledger(self):
        with self.pg_dest.connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    WITH orders_data AS (
                        SELECT 
                            c.courier_id,
                            c.courier_name, 
                            o.order_key,
                            ts.year AS settlement_year,
                            ts.month AS settlement_month,
                            d.rate,
                            d.tip_sum,
                            SUM(p.total_sum) AS order_total_sum
                        FROM dds.dm_orders AS o
                        JOIN dds.dm_couriers AS c ON o.courier_id = c.courier_id
                        JOIN dds.dm_timestamps AS ts ON o.timestamp_id = ts.id
                        JOIN dds.fct_deliveries AS d ON o.order_key = d.order_id 
                        JOIN dds.fct_product_sales AS p ON o.id = p.order_id 
                        WHERE o.order_status = 'CLOSED'
                        GROUP BY 
                            c.courier_id,
                            c.courier_name,
                            o.order_key,
                            ts.YEAR,
                            ts.MONTH, 
                            d.rate,
                            d.tip_sum 
                    ),


                    courier_summary AS(
                        SELECT 
                            courier_id, 
                            courier_name,
                            settlement_year,
                            settlement_month,
                            COUNT(order_key) AS orders_count,
                            SUM(order_total_sum) AS orders_total_sum,
                            AVG(rate) AS rate_avg,
                            SUM(tip_sum) AS courier_tips_sum
                        FROM orders_data 
                        GROUP BY
                            courier_id,
                            courier_name,
                            settlement_year,
                            settlement_month
                    ),

                    order_percentage AS ( 
                        SELECT
                            o.courier_id, 
                            o.settlement_year,
                            o.settlement_month,
                            CASE
                                WHEN s.rate_avg < 4 THEN
                                    CASE WHEN (o.order_total_sum * 0.05) > 100 THEN (o.order_total_sum * 0.05) ELSE 100 END
                                WHEN s.rate_avg >= 4 AND s.rate_avg < 4.5 THEN
                                    CASE WHEN (o.order_total_sum * 0.07) > 150 THEN (o.order_total_sum * 0.07) ELSE 150 END
                                WHEN s.rate_avg >= 4.5 AND s.rate_avg < 4.9 THEN
                                    CASE WHEN (o.order_total_sum * 0.08) > 175 THEN (o.order_total_sum * 0.08) ELSE 175 END
                                ELSE
                                    CASE WHEN (o.order_total_sum * 0.10) > 200 THEN (o.order_total_sum * 0.10) ELSE 200 END
                            END AS tips_per_order
                        FROM orders_data AS o
                        JOIN courier_summary AS s
                        ON o.courier_id = s.courier_id
                        AND o.settlement_year = s.settlement_year
                        AND o.settlement_month = s.settlement_month 	
                    ),

                    courier_total_monthly AS (
                        SELECT
                            courier_id,
                            settlement_year,
                            settlement_month,
                            SUM(tips_per_order) AS courier_order_sum
                        FROM order_percentage
                        GROUP BY courier_id, settlement_year, settlement_month
                    )

                    INSERT INTO cdm.dm_courier_ledger(
                        courier_id,
                        courier_name,
                        settlement_year,
                        settlement_month,
                        orders_count,
                        orders_total_sum,
                        rate_avg,
                        order_processing_fee,
                        courier_order_sum,
                        courier_tips_sum,
                        courier_reward_sum
                    )

                    SELECT 
                        s.courier_id,
                        s.courier_name,
                        s.settlement_year,
                        s.settlement_month,
                        s.orders_count,
                        s.orders_total_sum,
                        s.rate_avg,
                        s.orders_total_sum * 0.25 AS order_processing_fee,
                        c.courier_order_sum,
                        s.courier_tips_sum,
                        c.courier_order_sum + (s.courier_tips_sum * 0.95) AS courier_reward_sum	
                    FROM courier_summary AS s
                    JOIN courier_total_monthly AS c ON s.courier_id = c.courier_id AND s.settlement_year = c.settlement_year AND s.settlement_month = c.settlement_month


                    ON CONFLICT (courier_id, settlement_year, settlement_month) DO UPDATE 
                    SET 
                        courier_name = EXCLUDED.courier_name,
                        orders_count = EXCLUDED.orders_count,
                        orders_total_sum = EXCLUDED.orders_total_sum,
                        rate_avg = EXCLUDED.rate_avg,
                        order_processing_fee = EXCLUDED.order_processing_fee,
                        courier_order_sum = EXCLUDED.courier_order_sum,
                        courier_tips_sum = EXCLUDED.courier_tips_sum,
                        courier_reward_sum = EXCLUDED.courier_reward_sum;
                    """
                )
                self.log.info(f"Loaded {cur.rowcount} rows into dm_courier_ledger.")