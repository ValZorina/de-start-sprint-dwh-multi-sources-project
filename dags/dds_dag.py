import logging

import pendulum
from airflow.decorators import dag, task

from lib import ConnectionBuilder
from dm_users_loader import DmUsersLoader
from dm_restaurants_loader import DmRestaurantsLoader
from dm_timestamps_loader import DmTimestampsLoader
from dm_products_loader import DmProductsLoader
from dm_courier_loader import DmCouriersLoader
from dm_orders_loader import DmOrdersLoader
from fct_product_sales_loader import FctProductSalesLoader
from fct_deliveries_loader import FctDeliveriesLoader

log = logging.getLogger(__name__)


@dag(
    schedule_interval='0/15 * * * *',
    start_date=pendulum.datetime(2022, 5, 5, tz="UTC"),
    catchup=False,
    tags=['sprint5', 'dds'],
    is_paused_upon_creation=False
)
def sprint5_dds_load_dag():
    dwh_pg_connect = ConnectionBuilder.pg_conn("PG_WAREHOUSE_CONNECTION")

    @task(task_id="dm_users_load")
    def load_dm_users():
        loader = DmUsersLoader(dwh_pg_connect, log)
        loader.load_users()

    @task(task_id="dm_restaurants_load")
    def load_dm_restaurants():
        loader = DmRestaurantsLoader(dwh_pg_connect, log)
        loader.load_restaurants()

    @task(task_id="dm_timestamps_load")
    def load_dm_timestamps():
        loader = DmTimestampsLoader(dwh_pg_connect, log)
        loader.load_timestamps()

    @task(task_id="dm_products_load")
    def load_dm_products():
        loader = DmProductsLoader(dwh_pg_connect, log)
        loader.load_products()

    @task(task_id="dm_couriers_load")
    def load_dm_couriers():
        loader = DmCouriersLoader(dwh_pg_connect, log)
        loader.load_couriers()

    @task(task_id="dm_orders_load")
    def load_dm_orders():
        loader = DmOrdersLoader(dwh_pg_connect, log)
        loader.load_orders()

    @task(task_id="fct_product_sales_load")
    def load_fct_product_sales():
        loader = FctProductSalesLoader(dwh_pg_connect, log)
        loader.load_sales()

    @task(task_id="fct_deliveries_load")
    def load_fct_deliveries():
        loader = FctDeliveriesLoader(dwh_pg_connect, log)
        loader.load_deliveries()


    load_dm_users() >> load_dm_restaurants() >> load_dm_timestamps() >> load_dm_products() >> load_dm_couriers() >> load_dm_orders() >> load_fct_product_sales() >> load_fct_deliveries()


sprint5_dds_load_dag = sprint5_dds_load_dag()
