"""
airflow_dag.py
==============

Apache Airflow DAG that automates the full mini data pipeline:

    scrape  ->  clean  ->  load

Schedule: once every 24 hours (``@daily``) -- satisfies the
"no more than once per day" requirement.

Each task calls the corresponding module from ``src/``:
  * scrape : drive Playwright on the live SPA and collect raw products
  * clean  : deduplicate / normalize / type-convert the records
  * load   : create the SQLite table and insert the cleaned data

The DAG has logging (via the task logger) and automatic retries.
"""
import logging
import os
import sys
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

# Make the project root importable so `from src import ...` works no matter
# which directory Airflow executes the DAG from (symlink-safe: resolve realpath
# and walk up until we find the `src` package).
_HERE = os.path.dirname(os.path.realpath(__file__))
_root = _HERE
while _root != os.path.dirname(_root):
    if os.path.isdir(os.path.join(_root, "src")):
        break
    _root = os.path.dirname(_root)
PROJECT_ROOT = _root
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from src import scraper, cleaner, loader  # noqa: E402

logger = logging.getLogger("airflow.biosfera")

default_args = {
    "owner": "Nurlan Shynggyskhan",
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "start_date": datetime(2025, 1, 1),
    "email_on_failure": False,
    "email_on_retry": False,
}


def _scrape():
    logger.info("TASK scrape: launching Playwright scraper on BIOSFERA catalog")
    n = len(scraper.scrape())
    logger.info("TASK scrape: collected %s raw products", n)


def _clean():
    logger.info("TASK clean: reading raw JSON and cleaning records")
    df = cleaner.run()
    logger.info("TASK clean: %s cleaned rows written", len(df))


def _load():
    logger.info("TASK load: creating SQLite schema and inserting cleaned rows")
    n = loader.load()
    logger.info("TASK load: %s rows now in SQLite 'products' table", n)


with DAG(
    dag_id="biosfera_medicines_pipeline",
    default_args=default_args,
    description="Scrape BIOSFERA medicines catalog (Playwright) -> clean -> load to SQLite",
    schedule="@daily",          # at most once per 24 hours
    catchup=False,
    max_active_runs=1,
    tags=["final-project", "web-scraping", "sqlite"],
) as dag:

    scrape_task = PythonOperator(
        task_id="scrape",
        python_callable=_scrape,
    )
    clean_task = PythonOperator(
        task_id="clean",
        python_callable=_clean,
    )
    load_task = PythonOperator(
        task_id="load",
        python_callable=_load,
    )

    scrape_task >> clean_task >> load_task
