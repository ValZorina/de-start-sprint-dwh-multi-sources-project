import json
import requests
from datetime import datetime, timedelta
from logging import Logger

from lib import PgConnect


class ApiLoader:

    def __init__(
        self,
        pg_dest: PgConnect,
        nickname: str,
        cohort: str,
        api_key: str,
        log: Logger
    ) -> None:
        self.pg_dest = pg_dest
        self.log = log
        self.headers = {
            "X-Nickname": nickname,
            "X-Cohort": cohort,
            "X-API-KEY": api_key
        }

    def getting_data(self, ending, sort_field):
        url = f"https://d5d04q7d963eapoepsqr.apigw.yandexcloud.net/{ending}"

        all_data = []
        offset = 0
        limit = 50

        while True:
            params = {
                "limit": limit,
                "offset": offset,
                "sort_field": sort_field,
                "sort_direction": "asc"
            }

            if ending == "deliveries":
                date_to = datetime.now()
                date_from = date_to - timedelta(days=7)

                params ["from"] = date_from.strftime("%Y-%m-%d %H:%M:%S")
                params ["to"] = date_to.strftime("%Y-%m-%d %H:%M:%S")

            response = requests.get(
                url,
                headers=self.headers,
                params=params
            )

            response.raise_for_status()

            data = response.json()

            if not data:
                break

            all_data.extend(data)

            if len(data) < limit:
                break

            offset = offset + len(data)

        return all_data

    def load_couriers(self):

        couriers = self.getting_data(
            ending="couriers",
            sort_field="id"
        )

        with self.pg_dest.connection() as conn:
            with conn.cursor () as cur:
                
                for cour in couriers:
                    object_id = str(cour["_id"])
                    object_value = json.dumps(cour, default=str, ensure_ascii=False)

                    cur.execute(
                        """
                        INSERT INTO stg.couriers_api (object_id, object_value, load_ts)
                        VALUES (%(object_id)s, %(object_value)s, NOW())
                        ON CONFLICT (object_id) DO UPDATE
                        SET
                            object_value = EXCLUDED.object_value,
                            load_ts = NOW()
                        """,
                        {
                            "object_id": object_id,
                            "object_value": object_value
                        }

                    )

    def load_deliveries(self):

        deliveries = self.getting_data(
            ending="deliveries",
            sort_field="date"
        )

        with self.pg_dest.connection() as conn:
            with conn.cursor () as cur:

                for deliv in deliveries:
                    object_id = str(deliv["delivery_id"])
                    order_id = str(deliv["order_id"])
                    order_ts = deliv["order_ts"]
                    delivery_ts = deliv["delivery_ts"]
                    object_value = json.dumps(deliv, default=str, ensure_ascii=False)

                    cur.execute(
                        """
                        INSERT INTO stg.deliveries_api (object_id, object_value, order_id, order_ts, delivery_ts, load_ts)
                        VALUES (%(object_id)s, %(object_value)s, %(order_id)s, %(order_ts)s, %(delivery_ts)s, NOW())
                        ON CONFLICT (object_id) DO UPDATE
                        SET
                            object_value = EXCLUDED.object_value,
                            order_id = EXCLUDED.order_id,
                            order_ts = EXCLUDED.order_ts,
                            delivery_ts = EXCLUDED.delivery_ts,
                            load_ts = NOW()
                        """,
                        {
                            "object_id": object_id,
                            "object_value": object_value,
                            "order_id": order_id,
                            "order_ts": order_ts,
                            "delivery_ts": delivery_ts
                        }

                    )


    def load(self):
        self.load_couriers()
        self.load_deliveries()
