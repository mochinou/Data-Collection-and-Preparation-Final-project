"""
Central configuration for the Biosfera scraping pipeline.

All paths are resolved relative to the *project root* (the folder that contains
this `src/` directory) so the code works no matter the current working directory
-- important because Apache Airflow runs tasks from its own HOME directory.
"""
import os

# Project root = parent of the `src` folder
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")

# Pipeline artifact locations
RAW_PATH = os.path.join(DATA_DIR, "raw_products.json")        # scraped, un-cleaned data
CLEANED_PATH = os.path.join(DATA_DIR, "cleaned_products.csv") # cleaned data
DB_PATH = os.path.join(DATA_DIR, "output.db")                 # final SQLite database

# Target website
SITE_NAME = "BIOSFERA (Интернет-аптека БИОСФЕРА)"
CATALOG_URL = "https://biosfera.kz/catalog/lekarstvennye-sredstva"
CATEGORY = "lekarstvennye-sredstva"   # "Medicines" category slug
CATEGORY_LABEL = "Лекарственные средства (Medicines)"

# Backend JSON endpoint that the website's own JavaScript calls to render the
# product list (we capture this same payload from a real browser).
API_URL = "https://back.biosfera.kz/products"

# City used for geolocation / availability (Almaty)
CITY = "Алматы"

# How many raw products to collect. The category has ~16k items, so 1200 is a
# safe target that comfortably exceeds the 200-record minimum after cleaning.
TARGET_RECORDS = 1200
PAGE_LIMIT = 50          # the API caps `limit` at 50
REQUEST_PAUSE = 0.2      # polite pause between paginated requests (seconds)
