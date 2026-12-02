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


class StgOrdersRepository:
    def __init__(self, pg: PgConnect) -> None:
        self._db = pg

    def list_orders(self) -> List[StgOrderObj]:
        with self._db.client().cursor(row_factory=class_row(StgOrderObj)) as cur:
            cur.execute("SELECT object_value FROM stg.ordersystem_orders;")
            return cur.fetchall()


class DdsTimestampsRepository:
    def insert_timestamp(self, conn: Connection, ts: datetime) -> None:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM dds.dm_timestamps WHERE ts = %(ts)s;", {"ts": ts})
            if not cur.fetchone():
                cur.execute(
                    """
                    INSERT INTO dds.dm_timestamps (ts, year, month, day, date, time)
                    VALUES (%(ts)s, %(year)s, %(month)s, %(day)s, %(date)s, %(time)s);
                    """,
                    {
                        "ts": ts,
                        "year": ts.year,
                        "month": ts.month,
                        "day": ts.day,
                        "date": ts.date(),
                        "time": ts.time()
                    }
                )


class DmTimestampsLoader:
    def __init__(self, pg_dest: PgConnect, log: Logger) -> None:
        self.pg_dest = pg_dest
        self.stg = StgOrdersRepository(pg_dest)
        self.dds = DdsTimestampsRepository()
        self.log = log

    def load_timestamps(self):
        with self.pg_dest.connection() as conn:
            orders = self.stg.list_orders()
            self.log.info(f"Found {len(orders)} orders in STG to extract timestamps.")
            
            processed_ts = set()

            for order in orders:
                order_json = str2json(order.object_value)
                
                final_status = order_json.get("final_status")
                if final_status not in ("CLOSED", "CANCELLED"):
                    continue
                
                date_str = order_json.get("date")
                if not date_str:
                    continue
                    
                dt = datetime.fromisoformat(date_str.replace("Z", "+00:00"))
                
                if dt not in processed_ts:
                    self.dds.insert_timestamp(conn, dt)
                    processed_ts.add(dt)

            self.log.info(f"Timestamps loading to DDS finished. Processed {len(processed_ts)} unique timestamps.")