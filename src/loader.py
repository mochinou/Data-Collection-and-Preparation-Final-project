"""
loader.py
=========

Loads the cleaned product data into a SQLite3 database.

  * Creates the `products` table (clear, typed schema).
  * Inserts the cleaned rows with INSERT OR REPLACE (idempotent re-runs).
  * Reports the final row count.

The schema creation SQL is also exported as `SCHEMA_SQL` and written to
`src/schema.sql` so the table design is visible as a standalone script.
"""
import logging
import os
import sqlite3
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from config import CLEANED_PATH, DB_PATH, DATA_DIR
except ImportError:  # pragma: no cover
    from src.config import CLEANED_PATH, DB_PATH, DATA_DIR

logger = logging.getLogger("loader")

# Column order MUST match the INSERT statement below.
COLUMNS = [
    "id", "guid", "title", "title_kz", "price", "base_price",
    "discount_percent", "category", "image", "image_url",
    "is_prescription", "prescription_strong", "made_in_kazakhstan",
    "is_best_seller", "is_product_of_the_day", "exclusive", "available",
    "balance_available", "purchase_count", "available_cities_count",
    "available_cities", "created_at",
]

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS products (
    id                        TEXT PRIMARY KEY,
    guid                     TEXT,
    title                    TEXT,
    title_kz                 TEXT,
    price                    INTEGER,
    base_price               INTEGER,
    discount_percent         REAL,
    category                 TEXT,
    image                    TEXT,
    image_url                TEXT,
    is_prescription          INTEGER,
    prescription_strong      INTEGER,
    made_in_kazakhstan       INTEGER,
    is_best_seller           INTEGER,
    is_product_of_the_day    INTEGER,
    exclusive                INTEGER,
    available                INTEGER,
    balance_available        INTEGER,
    purchase_count           INTEGER,
    available_cities_count   INTEGER,
    available_cities         TEXT,
    created_at               TEXT
);
"""


def create_schema(conn: sqlite3.Connection):
    conn.execute(SCHEMA_SQL)
    conn.commit()
    logger.info("Schema ready (table 'products')")


def load(df: pd.DataFrame = None, db_path: str = DB_PATH,
         cleaned_path: str = CLEANED_PATH) -> int:
    if df is None:
        df = pd.read_csv(cleaned_path)

    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    try:
        create_schema(conn)

        rows = []
        for _, row in df.iterrows():
            values = []
            for col in COLUMNS:
                val = row[col] if col in df.columns else None
                # turn NaN / NaT into NULL
                if val is None or (isinstance(val, float) and pd.isna(val)):
                    val = None
                values.append(val)
            rows.append(tuple(values))

        placeholders = ",".join(["?"] * len(COLUMNS))
        col_sql = ",".join(COLUMNS)
        conn.executemany(
            f"INSERT OR REPLACE INTO products ({col_sql}) VALUES ({placeholders})",
            rows,
        )
        conn.commit()

        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        logger.info("Loaded %s rows into %s", count, db_path)
        return count
    finally:
        conn.close()


def write_schema_script(path: str = None):
    """Write the standalone schema SQL file (required deliverable)."""
    if path is None:
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "schema.sql")
    with open(path, "w", encoding="utf-8") as f:
        f.write("-- BIOSFERA medicines pipeline: SQLite schema\n")
        f.write("-- Run with: sqlite3 data/output.db < src/schema.sql\n\n")
        f.write(SCHEMA_SQL.strip() + "\n")
    logger.info("Wrote schema script -> %s", path)
    return path


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s | %(levelname)s | %(message)s")
    write_schema_script()
    load()
