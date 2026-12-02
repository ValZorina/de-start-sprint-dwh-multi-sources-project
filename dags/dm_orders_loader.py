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


class DdsOrdersRepository:
    def get_restaurant_id(self, conn: Connection, source_rest_id: str, order_ts: datetime) -> int:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT id FROM dds.dm_restaurants 
                WHERE restaurant_id = %(rest_id)s 
                  AND %(order_ts)s >= active_from AND %(order_ts)s < active_to
                LIMIT 1;
                """, 
                {"rest_id": source_rest_id, "order_ts": order_ts}
            )
            row = cur.fetchone()
            if row:
                return row[0]
            cur.execute(
                "SELECT id FROM dds.dm_restaurants WHERE restaurant_id = %(rest_id)s ORDER BY active_from ASC LIMIT 1;", 
                {"rest_id": source_rest_id}
            )
            row = cur.fetchone()
            return row[0] if row else None

    def get_timestamp_id(self, conn: Connection, order_ts: datetime) -> int:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM dds.dm_timestamps WHERE ts = %(ts)s LIMIT 1;", {"ts": order_ts})
            row = cur.fetchone()
            return row[0] if row else None

    def get_user_id(self, conn: Connection, source_user_id: str) -> int:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM dds.dm_users WHERE user_id = %(user_id)s LIMIT 1;", {"user_id": source_user_id})
            row = cur.fetchone()
            return row[0] if row else None

    def get_courier_id(self, conn: Connection, order_key: str) -> str:
        with conn.cursor() as cur:
            cur.execute("SELECT object_value::json ->> 'courier_id' from stg.deliveries_api WHERE order_id = %(order_key)s LIMIT 1;", {"order_key": order_key})
            row = cur.fetchone()
            return row[0] if row else None

    def insert_order(self, conn: Connection, order_key: str, order_status: str, restaurant_id: int, timestamp_id: int, user_id: int, courier_id: str) -> None:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM dds.dm_orders WHERE order_key = %(order_key)s;", {"order_key": order_key})
            if not cur.fetchone():
                cur.execute(
                    """
                    INSERT INTO dds.dm_orders (order_key, order_status, restaurant_id, timestamp_id, user_id, courier_id)
                    VALUES (%(order_key)s, %(order_status)s, %(restaurant_id)s, %(timestamp_id)s, %(user_id)s, %(courier_id)s);
                    """,
                    {
                        "order_key": order_key,
                        "order_status": order_status,
                        "restaurant_id": restaurant_id,
                        "timestamp_id": timestamp_id,
                        "user_id": user_id,
                        "courier_id": courier_id
                    }
                )


class DmOrdersLoader:
    def __init__(self, pg_dest: PgConnect, log: Logger) -> None:
        self.pg_dest = pg_dest
        self.stg = StgOrdersRepository(pg_dest)
        self.dds = DdsOrdersRepository()
        self.log = log

    def load_orders(self):
        with self.pg_dest.connection() as conn:
            orders = self.stg.list_orders()
            self.log.info(f"Found {len(orders)} orders in STG.")
            
            processed_orders = 0

            for order in orders:
                order_json = str2json(order.object_value)
                
                order_key = order_json.get("_id")
                order_status = order_json.get("final_status")
                source_rest_id = order_json.get("restaurant", {}).get("id")
                source_user_id = order_json.get("user", {}).get("id")
                date_str = order_json.get("date")
                
                if not all([order_key, order_status, source_rest_id, source_user_id, date_str]):
                    continue
                
                order_ts = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                
                dds_rest_id = self.dds.get_restaurant_id(conn, source_rest_id, order_ts)
                dds_ts_id = self.dds.get_timestamp_id(conn, order_ts)
                dds_user_id = self.dds.get_user_id(conn, source_user_id)
                dds_courier_id = self.dds.get_courier_id(conn, order_key)
                
                if all([dds_rest_id, dds_ts_id, dds_user_id]):
                    self.dds.insert_order(conn, order_key, order_status, dds_rest_id, dds_ts_id, dds_user_id, dds_courier_id)
                    processed_orders += 1

            self.log.info(f"Orders loading to DDS finished. Processed {processed_orders} orders.")
            