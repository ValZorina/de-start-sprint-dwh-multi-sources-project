from logging import Logger
from typing import List
from datetime import datetime

from lib import PgConnect
from lib.dict_util import str2json
from psycopg import Connection
from psycopg.rows import class_row
from pydantic import BaseModel


class StgRestaurantObj(BaseModel):
    object_id: str
    object_value: str
    update_ts: datetime


class StgRestaurantsRepository:
    def __init__(self, pg: PgConnect) -> None:
        self._db = pg

    def list_restaurants(self) -> List[StgRestaurantObj]:
        with self._db.client().cursor(row_factory=class_row(StgRestaurantObj)) as cur:
            cur.execute("SELECT object_id, object_value, update_ts FROM stg.ordersystem_restaurants;")
            return cur.fetchall()


class DdsRestaurantsRepository:
    def insert_restaurant(self, conn: Connection, restaurant_id: str, restaurant_name: str, active_from: datetime) -> None:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM dds.dm_restaurants WHERE restaurant_id = %(restaurant_id)s;", {"restaurant_id": restaurant_id})
            if not cur.fetchone():
                cur.execute(
                    """
                    INSERT INTO dds.dm_restaurants (restaurant_id, restaurant_name, active_from, active_to)
                    VALUES (%(restaurant_id)s, %(restaurant_name)s, %(active_from)s, '2099-12-31 00:00:00');
                    """,
                    {
                        "restaurant_id": restaurant_id, 
                        "restaurant_name": restaurant_name, 
                        "active_from": active_from
                    }
                )


class DmRestaurantsLoader:
    def __init__(self, pg_dest: PgConnect, log: Logger) -> None:
        self.pg_dest = pg_dest
        self.stg = StgRestaurantsRepository(pg_dest)
        self.dds = DdsRestaurantsRepository()
        self.log = log

    def load_restaurants(self):
        with self.pg_dest.connection() as conn:
            restaurants = self.stg.list_restaurants()
            self.log.info(f"Found {len(restaurants)} restaurants in STG.")
            
            for r in restaurants:

                r_json = str2json(r.object_value)
                r_name = r_json.get("name", "")
                
                self.dds.insert_restaurant(conn, r.object_id, r_name, r.update_ts)
            
            self.log.info("Restaurants loading to DDS finished.")