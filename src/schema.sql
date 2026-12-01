-- BIOSFERA medicines pipeline: SQLite schema
-- Run with: sqlite3 data/output.db < src/schema.sql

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
