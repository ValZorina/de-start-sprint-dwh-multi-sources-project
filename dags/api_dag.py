import logging

import pendulum
from airflow.decorators import dag, task

from lib import ConnectionBuilder
from api_loader import ApiLoader

log = logging.getLogger(__name__)


@dag(
    schedule_interval='0/15 * * * *',
    start_date=pendulum.datetime(2022, 5, 5, tz="UTC"),
    catchup=False,
    tags=['sprint5', 'api', 'stg'],
    is_paused_upon_creation=False
)
def sprint5_stg_api_dag():
    dwh_pg_connect = ConnectionBuilder.pg_conn("PG_WAREHOUSE_CONNECTION")

    @task(task_id="stg_api_load")
    def stg_api_load():
        loader = ApiLoader(
            pg_dest=dwh_pg_connect,
            nickname="Eerieocean",
            cohort="18",
            api_key="25c27781-8fde-4b30-a22e-524044a7580f",
            log=log
        )
        loader.load()

    stg_api_load()


sprint5_stg_api_dag = sprint5_stg_api_dag()