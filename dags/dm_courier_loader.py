from logging import Logger
from typing import List
from datetime import datetime

from lib import PgConnect
from lib.dict_util import str2json
from psycopg import Connection
from psycopg.rows import class_row
from pydantic import BaseModel


class StgCouriersObj(BaseModel):
    object_id: str
    object_value: str


class StgCouriersRepository:
    def __init__(self, pg: PgConnect) -> None:
        self._db = pg

    def list_couriers(self) -> List[StgCouriersObj]:
        with self._db.client().cursor(row_factory=class_row(StgCouriersObj)) as cur:
            cur.execute("SELECT object_id, object_value::TEXT FROM stg.couriers_api;")
            return cur.fetchall()


class DdsCouriersRepository:
    def insert_couriers(self, conn: Connection, courier_id: str, courier_name: str) -> None:
        with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO dds.dm_couriers (courier_id, courier_name)
                    VALUES (%(courier_id)s, %(courier_name)s)
                    ON CONFLICT (courier_id) DO UPDATE
                    SET courier_name = EXCLUDED.courier_name;
                    """,
                    {
                        "courier_id": courier_id, 
                        "courier_name": courier_name
                    }
                )


class DmCouriersLoader:
    def __init__(self, pg_dest: PgConnect, log: Logger) -> None:
        self.pg_dest = pg_dest
        self.stg = StgCouriersRepository(pg_dest)
        self.dds = DdsCouriersRepository()
        self.log = log

    def load_couriers(self):
        with self.pg_dest.connection() as conn:
            couriers = self.stg.list_couriers()
            self.log.info(f"Found {len(couriers)} couriers in STG.")
            
            for cour in couriers:

                courier_json = str2json(cour.object_value)
                courier_name = courier_json.get("name", "Unknown")
                
                self.dds.insert_couriers(conn, cour.object_id, courier_name)
            
            self.log.info("Couriers loading to DDS finished.")