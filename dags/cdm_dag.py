import logging

import pendulum
from airflow.decorators import dag, task

from lib import ConnectionBuilder
from cdm_settlement_report_loader import CdmSettlementReportLoader
from cdm_courier_ledger_loader import CdmCourierLedgerLoader

log = logging.getLogger(__name__)


@dag(
    schedule_interval='0/15 * * * *',
    start_date=pendulum.datetime(2022, 5, 5, tz="UTC"),
    catchup=False,
    tags=['sprint5', 'cdm'],
    is_paused_upon_creation=False
)
def sprint5_cdm_dag():
    dwh_pg_connect = ConnectionBuilder.pg_conn("PG_WAREHOUSE_CONNECTION")

    @task(task_id="dm_settlement_report_load")
    def load_report():
        loader = CdmSettlementReportLoader(dwh_pg_connect, log)
        loader.load_report()

    @task(task_id="dm_courier_ledger_load")
    def load_ledger():
        loader = CdmCourierLedgerLoader(dwh_pg_connect, log)
        loader.load_ledger()

    load_report() >> load_ledger()


sprint5_cdm_dag = sprint5_cdm_dag()