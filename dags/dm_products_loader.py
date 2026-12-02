from logging import Logger
from typing import List
from datetime import datetime

from lib import PgConnect
from lib.dict_util import str2json
from psycopg import Connection
from psycopg.rows import class_row
from pydantic import BaseModel


class StgOrderObj(BaseModel):
    object_value: str
    update_ts: datetime


class StgOrdersRepository:
    def __init__(self, pg: PgConnect) -> None:
        self._db = pg

    def list_orders(self) -> List[StgOrderObj]:
        with self._db.client().cursor(row_factory=class_row(StgOrderObj)) as cur:
            cur.execute("SELECT object_value, update_ts FROM stg.ordersystem_orders;")
            return cur.fetchall()


class DdsProductsRepository:
    def get_restaurant_id(self, conn: Connection, source_rest_id: str, order_ts: datetime) -> int:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id FROM dds.dm_restaurants 
                WHERE restaurant_id = %(rest_id)s 
                  AND %(order_ts)s >= active_from 
                  AND %(order_ts)s < active_to
                LIMIT 1;
                """, 
                {"rest_id": source_rest_id, "order_ts": order_ts}
            )
            row = cur.fetchone()
            if row:
                return row[0]

            cur.execute(
                """
                SELECT id FROM dds.dm_restaurants
                WHERE restaurant_id = %(rest_id)s
                ORDER BY active_from ASC
                LIMIT 1;
                """,
                {"rest_id": source_rest_id}
            )
            row = cur.fetchone()
            return row[0] if row else None

    def insert_product(self, conn: Connection, product_id: str, name: str, price: float, active_from: datetime, restaurant_id: int) -> None:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id FROM dds.dm_products WHERE product_id = %(product_id)s AND restaurant_id = %(restaurant_id)s;", 
                {"product_id": product_id, "restaurant_id": restaurant_id}
            )
            if not cur.fetchone():
                cur.execute(
                    """
                    INSERT INTO dds.dm_products (product_id, product_name, product_price, active_from, active_to, restaurant_id)
                    VALUES (%(product_id)s, %(product_name)s, %(product_price)s, %(active_from)s, '2099-12-31 00:00:00', %(restaurant_id)s);
                    """,
                    {
                        "product_id": product_id,
                        "product_name": name,
                        "product_price": price,
                        "active_from": active_from,
                        "restaurant_id": restaurant_id
                    }
                )


class DmProductsLoader:
    def __init__(self, pg_dest: PgConnect, log: Logger) -> None:
        self.pg_dest = pg_dest
        self.stg = StgOrdersRepository(pg_dest)
        self.dds = DdsProductsRepository()
        self.log = log

    def load_products(self):
        with self.pg_dest.connection() as conn:
            orders = self.stg.list_orders()
            self.log.info(f"Found {len(orders)} orders in STG to extract products.")
            
            processed_products = set()

            for order in orders:
                order_json = str2json(order.object_value)
                
                restaurant_obj = order_json.get("restaurant", {})
                source_rest_id = restaurant_obj.get("id")
                if not source_rest_id:
                    continue
                
                dds_rest_id = self.dds.get_restaurant_id(conn, source_rest_id, order.update_ts)
                if not dds_rest_id:
                    continue
                
                order_items = order_json.get("order_items", [])
                for item in order_items:
                    prod_id = item.get("id")
                    prod_name = item.get("name")
                    prod_price = item.get("price")
                    
                    if not prod_id:
                        continue
                    
                    unique_key = (prod_id, dds_rest_id)
                    if unique_key not in processed_products:
                        self.dds.insert_product(
                            conn, prod_id, prod_name, prod_price, order.update_ts, dds_rest_id
                        )
                        processed_products.add(unique_key)

            self.log.info(f"Products loading to DDS finished. Processed {len(processed_products)} unique products.")