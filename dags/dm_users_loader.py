from logging import Logger
from typing import List

from lib import PgConnect
from lib.dict_util import str2json
from psycopg import Connection
from psycopg.rows import class_row
from pydantic import BaseModel



class StgUserObj(BaseModel):
    object_id: str
    object_value: str


class StgUsersRepository:
    def __init__(self, pg: PgConnect) -> None:
        self._db = pg

    def list_users(self) -> List[StgUserObj]:
        with self._db.client().cursor(row_factory=class_row(StgUserObj)) as cur:
            cur.execute("SELECT object_id, object_value FROM stg.ordersystem_users;")
            return cur.fetchall()


# Репозиторий для записи в DDS
class DdsUsersRepository:
    def insert_user(self, conn: Connection, user_id: str, user_name: str, user_login: str) -> None:
        with conn.cursor() as cur:
            cur.execute("SELECT id FROM dds.dm_users WHERE user_id = %(user_id)s;", {"user_id": user_id})
            if not cur.fetchone():
                cur.execute(
                    """
                    INSERT INTO dds.dm_users (user_id, user_name, user_login)
                    VALUES (%(user_id)s, %(user_name)s, %(user_login)s);
                    """,
                    {"user_id": user_id, "user_name": user_name, "user_login": user_login}
                )


class DmUsersLoader:
    def __init__(self, pg_dest: PgConnect, log: Logger) -> None:
        self.pg_dest = pg_dest
        self.stg = StgUsersRepository(pg_dest)
        self.dds = DdsUsersRepository()
        self.log = log

    def load_users(self):
        with self.pg_dest.connection() as conn:
            users = self.stg.list_users()
            self.log.info(f"Found {len(users)} users in STG.")
            
            for user in users:
                user_json = str2json(user.object_value)
                
                user_name = user_json.get("name", "")
                user_login = user_json.get("login", "")
                
                self.dds.insert_user(conn, user.object_id, user_name, user_login)
            
            self.log.info("Users loading to DDS finished.")
            