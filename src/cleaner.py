"""
cleaner.py
==========

Cleans and preprocesses the raw product records scraped from BIOSFERA.

Cleaning steps performed:
  * Remove duplicate records (by product id).
  * Drop rows missing essential fields (title or price).
  * Normalize text fields (trim, collapse whitespace, normalize unicode spaces).
  * Type conversions: price / base_price -> int, flags -> 0/1 booleans.
  * Handle missing values with sensible defaults.
  * Derive `discount_percent` when a product is discounted.
  * Validate price > 0.

Output: data/cleaned_products.csv
"""
import json
import logging
import os
import re
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from config import RAW_PATH, CLEANED_PATH, DATA_DIR, CATEGORY
except ImportError:  # pragma: no cover
    from src.config import RAW_PATH, CLEANED_PATH, DATA_DIR, CATEGORY

logger = logging.getLogger("cleaner")


# ---------------------------------------------------------------------------
# Small helper converters
# ---------------------------------------------------------------------------
def normalize_text(value):
    """Trim, collapse internal whitespace and normalize non-breaking spaces."""
    if value is None:
        return None
    text = str(value).replace("\u00a0", " ").strip()
    text = re.sub(r"\s+", " ", text)
    return text or None


def to_int(value):
    """Convert a price/int-ish value to int, stripping everything but digits."""
    if value is None:
        return None
    if isinstance(value, bool):
        return int(value)
    digits = re.sub(r"[^\d]", "", str(value))
    return int(digits) if digits else None


def to_flag(value):
    """Normalize a boolean-ish field to 0/1."""
    if isinstance(value, bool):
        return 1 if value else 0
    if value in (1, "1", "true", "True", "yes", "YES"):
        return 1
    return 0


# ---------------------------------------------------------------------------
# Core cleaning routine
# ---------------------------------------------------------------------------
def clean(records: list) -> pd.DataFrame:
    rows = []
    for rec in records:
        pid = rec.get("id")
        if not pid:
            continue

        title = normalize_text(rec.get("title"))
        if not title:                       # essential field missing
            continue

        price = to_int(rec.get("price"))
        base_price = to_int(rec.get("basePricePerItem")) or price

        discount = None
        if rec.get("hasDiscount") and base_price and price and base_price > price > 0:
            discount = round((base_price - price) / base_price * 100, 1)

        cities = rec.get("availableCities") or []
        if not isinstance(cities, list):
            cities = []

        rows.append({
            "id": pid,
            "guid": rec.get("GUID"),
            "title": title,
            "title_kz": normalize_text(rec.get("titleKz")),
            "price": price,
            "base_price": base_price,
            "discount_percent": discount,
            "category": CATEGORY,
            "image": rec.get("image"),
            "image_url": (f"https://back.biosfera.kz/uploads/images/Images/Products/{rec['image']}"
                          if rec.get("image") else None),
            "is_prescription": to_flag(rec.get("prescription")),
            "prescription_strong": to_flag(rec.get("prescriptionStrong")),
            "made_in_kazakhstan": to_flag(rec.get("madeInKazakhstan")),
            "is_best_seller": to_flag(rec.get("isBestSeller")),
            "is_product_of_the_day": to_flag(rec.get("isProductOfTheDay")),
            "exclusive": to_flag(rec.get("exclusive_product")),
            "available": to_flag(rec.get("available")),
            "balance_available": to_flag(rec.get("balanceAvailable")),
            "purchase_count": to_int(rec.get("purchaseCount")) or 0,
            "available_cities_count": len(cities),
            "available_cities": "; ".join(cities[:10]),
            "created_at": rec.get("createdAt"),
        })

    df = pd.DataFrame(rows)

    before = len(df)
    # 1) de-duplicate
    df = df.drop_duplicates(subset=["id"])
    # 2) drop rows with missing/non-positive price or missing title
    df = df[df["title"].notna() & df["price"].notna() & (df["price"] > 0)]
    df = df.reset_index(drop=True)

    removed = before - len(df)
    logger.info("Cleaning: %s raw rows -> %s clean rows (%s removed as dup/empty/invalid)",
                before, len(df), removed)
    return df


def run(raw_path: str = RAW_PATH, cleaned_path: str = CLEANED_PATH) -> pd.DataFrame:
    with open(raw_path, encoding="utf-8") as f:
        records = json.load(f)
    logger.info("Loaded %s raw records from %s", len(records), raw_path)

    df = clean(records)

    os.makedirs(DATA_DIR, exist_ok=True)
    df.to_csv(cleaned_path, index=False, encoding="utf-8")
    logger.info("Saved cleaned data -> %s (%s rows)", cleaned_path, len(df))
    return df


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s | %(levelname)s | %(message)s")
    run()
