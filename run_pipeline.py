"""
run_pipeline.py
===============

Convenience orchestrator to run the whole pipeline end-to-end without Airflow:

    python run_pipeline.py

It executes scraper -> cleaner -> loader in sequence and prints a short summary.
(The Airflow DAG performs the very same three steps on a schedule.)
"""
import logging
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from src import scraper, cleaner, loader

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger("pipeline")


def main():
    logger.info("=== STEP 1/3  SCRAPE ===")
    raw = scraper.scrape()

    logger.info("=== STEP 2/3  CLEAN ===")
    df = cleaner.run()

    logger.info("=== STEP 3/3  LOAD ===")
    n = loader.load(df)

    logger.info("=== DONE: %s raw -> %s clean -> %s loaded into SQLite ===",
                 len(raw), len(df), n)


if __name__ == "__main__":
    main()
