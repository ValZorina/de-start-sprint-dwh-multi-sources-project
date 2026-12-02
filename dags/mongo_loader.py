import json
from datetime import datetime
from logging import Logger

from examples.stg import EtlSetting, StgEtlSettingsRepository
from lib import PgConnect
from lib.dict_util import json2str
from lib.mongo_connect import MongoConnect
from psycopg import Connection


class MongoLoader:
    LAST_LOADED_TS_KEY = "last_loaded_ts"
    DEFAULT_TS = "1970-01-01T00:00:00"

    def __init__(
        self,
        mongo_connect: MongoConnect,
        pg_dest: PgConnect,
        collection: str,
        dest_table: str,
        wf_key: str,
        log: Logger,
        batch_limit: int = 100,
    ) -> None:
        self.mongo = mongo_connect
        self.pg_dest = pg_dest
        self.collection = collection
        self.dest_table = dest_table
        self.wf_key = wf_key
        self.log = log
        self.batch_limit = batch_limit
        self.settings_repository = StgEtlSettingsRepository()

    def _insert_doc(self, conn, object_id, object_value, update_ts):
        with conn.cursor() as cur:
            cur.execute(
                f"""
                    INSERT INTO {self.dest_table}(object_id, object_value, update_ts)
                    VALUES (%(object_id)s, %(object_value)s, %(update_ts)s)
                    ON CONFLICT (object_id) DO UPDATE
                    SET
                        object_value = EXCLUDED.object_value,
                        update_ts = EXCLUDED.update_ts
                """,
                {
                    "object_id": object_id,
                    "object_value": object_value,
                    "update_ts": update_ts,
                },
            )

    def load(self) -> None:
        with self.pg_dest.connection() as conn:
            wf_setting = self.settings_repository.get_setting(conn, self.wf_key)
            if not wf_setting:
                wf_setting = EtlSetting(
                    id=0,
                    workflow_key=self.wf_key,
                    workflow_settings={self.LAST_LOADED_TS_KEY: self.DEFAULT_TS},
                )

            last_loaded = datetime.fromisoformat(
                wf_setting.workflow_settings[self.LAST_LOADED_TS_KEY]
            )

            docs = list(
                self.mongo.client()[self.collection]
                .find({"update_ts": {"$gt": last_loaded}})
                .sort("update_ts", 1)
                .limit(self.batch_limit)
            )

            self.log.info(f"Found {len(docs)} documents in {self.collection} to load.")
            if not docs:
                self.log.info("Quitting.")
                return

            max_ts = last_loaded
            for doc in docs:
                object_id = str(doc.pop("_id"))
                update_ts = doc["update_ts"]
                object_value = json.dumps(doc, default=str, ensure_ascii=False)

                self._insert_doc(conn, object_id, object_value, update_ts)

                if update_ts > max_ts:
                    max_ts = update_ts

            wf_setting.workflow_settings[self.LAST_LOADED_TS_KEY] = max_ts.isoformat()
            wf_setting_json = json2str(wf_setting.workflow_settings)
            self.settings_repository.save_setting(
                conn, wf_setting.workflow_key, wf_setting_json
            )

            self.log.info(f"Load finished on {max_ts}")