# FINAL PROJECT REPORT

---

# Title Page

**Project title:** Building a Mini Data Pipeline "From Website to Database" for the
BIOSFERA Online Pharmacy Medicines Catalog

**Discipline:** Data Engineering / Web Scraping — Final Project

**Student:** Nurlan Shynggyskhan

**Selected website:**
[https://biosfera.kz/catalog/lekarstvennye-sredstva](https://biosfera.kz/catalog/lekarstvennye-sredstva)
— «Лекарственные средства» (Medicines) category of the BIOSFERA internet
pharmacy (Kazakhstan).

**Tools used:** Python 3, Playwright (headless Chromium), Pandas, SQLite3,
Apache Airflow 2.11.

**Submission date:** 2026-12-01

---

## 1. Objectives

The goal of this project is to build a complete, automated mini data pipeline that
moves data **from a dynamic website to a database**. Concretely, the assignment
required:

1. **Scrape** a JavaScript-rendered, dynamic website (infinite-scroll / client-side
   product lists) using **Selenium or Playwright**.
2. **Clean and preprocess** the collected data (de-duplication, missing-value
   handling, text normalization, type conversion).
3. **Store** the processed dataset into a **SQLite3** table with a clear schema.
4. **Automate** the whole workflow with **Apache Airflow**, scheduled at most once
   per day, including logging and retries, with at least one proven successful run.

The final deliverable demonstrates understanding of data extraction, cleaning,
storage, and task orchestration.

## 2. Selected Website

The chosen site is the **Medicines** catalog of **BIOSFERA**
(`biosfera.kz`) — one of the biggest online pharmacies in Kazakhstan. The catalog
URL is:

```
https://biosfera.kz/catalog/lekarstvennye-sredstva
```

**Why this site satisfies the "dynamic / JavaScript-rendered" requirement:**

* The catalog is a **Next.js Single Page Application**. A static HTTP `GET` of the
  page returns only the page shell (header, footer, category tree) — **no product
  data** is present in the initial HTML.
* Products are loaded **client-side**: after the browser confirms the visitor's
  city through a *"Ваш город"* (Your city) geolocation dialog, the front-end
  fetches product data from the backend JSON API
  `https://back.biosfera.kz/products?category=lekarstvennye-sredstva&page=…&limit=…`.
* The backend reports **16,429** products in this single category — far more than
  the required 200-record minimum after cleaning.

Because the content only appears after JavaScript execution and user interaction,
a real browser automation tool is mandatory — fulfilling the assignment's core
constraint.

## 3. Methodology

The pipeline follows a classic **extract → transform → load (ETL)** pattern,
orchestrated by Airflow:

```
   Playwright (headless Chromium)
          │  open catalog, handle city dialog, scroll,
          │  collect paginated product payload
          ▼
   data/raw_products.json  (raw scrape)
          │
          ▼
   cleaner.py  (dedupe, normalize, type-cast, derive discount)
          │
          ▼
   data/cleaned_products.csv
          │
          ▼
   loader.py  →  SQLite  data/output.db  (table: products)
```

### 3.1 Data collection (scraper.py — Playwright)
* Launch **headless Chromium** via Playwright's synchronous API.
* Navigate to the catalog URL and wait for the DOM.
* **Dynamic-content handling:** detect and confirm the *"Ваш город"* geolocation
  dialog by clicking the `Да` (Yes) button, granting geolocation permissions so
  the city (Almaty) is auto-detected.
* Scroll the page to trigger any lazy / infinite-scroll rendering.
* Collect the structured product payload the site's own JavaScript consumes,
  paginating the backend endpoint until the configured target (default 1200 raw
  products) is reached. Each record includes `id, GUID, title, titleKz, price,
  basePricePerItem, image, is_prescription, madeInKazakhstan, is_best_seller,
  available, availableCities, createdAt`, and more.

### 3.2 Cleaning & preprocessing (cleaner.py)
* **Remove duplicates** by product `id`.
* **Handle missing values** — drop rows missing a title or with a non-positive
  price; convert `NaN` to `NULL`; default counts to 0.
* **Normalize text** — trim, collapse internal whitespace, normalize unicode
  (non-breaking) spaces.
* **Type conversions** — `price` / `base_price` → `INTEGER`; boolean flags →
  `0/1`.
* **Derive** `discount_percent` from `base_price` and `price` when a product is
  discounted.

### 3.3 Storage (loader.py + schema.sql)
* A clear, typed **SQLite schema** (`products` table) is created with
  `CREATE TABLE IF NOT EXISTS`.
* Cleaned rows are inserted with `INSERT OR REPLACE` (idempotent re-runs).
* The standalone `src/schema.sql` script documents the schema.

### 3.4 Automation (airflow_dag.py)
* A DAG `biosfera_medicines_pipeline` with three `PythonOperator` tasks:
  `scrape → clean → load`.
* **Schedule `@daily`** → runs at most once every 24 hours.
* **Retries:** 3 attempts with a 5-minute `retry_delay`.
* **Logging:** every task logs through the Airflow task logger; logs are persisted
  under `airflow_home/logs/`.

## 4. Implementation Details

| Component | File | Responsibility |
|-----------|------|----------------|
| Config | `src/config.py` | Centralized paths & constants (project-root aware) |
| Scraper | `src/scraper.py` | Playwright browser automation + dynamic dialog handling |
| Cleaner | `src/cleaner.py` | De-duplication, normalization, type casting |
| Loader | `src/loader.py` | SQLite schema creation + bulk insert |
| Orchestrator | `run_pipeline.py` | Manual end-to-end run without Airflow |
| Scheduler | `airflow_dag.py` | Airflow DAG (scrape→clean→load), `@daily` |

Key engineering choices:
* **Project-root-aware paths** (`config.py`) so the code runs identically from the
  project folder, via `run_pipeline.py`, or inside Airflow's runtime.
* **Graceful dynamic-content handling** — the city dialog is waited for and
  confirmed; the scraper degrades gracefully if it is absent.
* **Polite pagination** with a small inter-request pause.

## 5. Results

A complete run was executed and verified:

* **Raw scraped records:** 1,232 unique products (target 1,200).
* **After cleaning:** 1,232 clean rows (0 removed as duplicate/empty/invalid).
* **Loaded into SQLite `products`:** 1,232 rows.
* **Data quality checks:**
  * Duplicate `id`s: **0**
  * Null/empty titles: **0**
  * Price range: **20 – 301,450 KZT** (avg ≈ 4,139 KZT)
  * Prescription items: **399**
  * Made-in-Kazakhstan items: **150**
  * Discounted items: **35**

The **Apache Airflow DAG was executed successfully** (`airflow dags test
biosfera_medicines_pipeline 2025-01-01`); all three tasks (`scrape`, `clean`,
`load`) finished with state **SUCCESS** and the DagRun was recorded as
**success**. Logs clearly show the pipeline executing end-to-end.

### 5.1 Sample records (from `products`)

| id | title | price (KZT) | prescription | available |
|----|-------|------------:|:-------------:|:---------:|
| 6888b1d92525974e1d02d847 | Супра Вит Витамин С 850 мг №20 табл.шип. | 1540 | no | yes |
| 6888b1d92525974e1d02d834 | Адаптол 300 мг №20 капс. | 3590 | yes | yes |
| 6888b1d92525974e1d02d84a | Ароматика 20 мл масло косметическое аргана | 1730 | no | yes |

## 6. Conclusion

The project delivers a fully working, automated pipeline that scrapes a
JavaScript-rendered website with Playwright, cleans and normalizes the data,
stores it in a SQLite database, and orchestrates the whole flow with Apache
Airflow on a daily schedule. It meets all stated requirements: dynamic-site
scraping, proper handling of dynamic content, ≥200 clean records (achieved 1,232),
a clear SQLite schema, and a scheduled, retrying, logged Airflow DAG with a
proven successful run.

## 7. How to reproduce

```bash
pip install -r requirements.txt
playwright install chromium

# Manual run (no Airflow):
python run_pipeline.py

# Airflow run:
export AIRFLOW_HOME=$(pwd)/airflow_home
airflow db migrate
mkdir -p $AIRFLOW_HOME/dags
ln -s $(pwd)/airflow_dag.py $AIRFLOW_HOME/dags/airflow_dag.py
airflow dags test biosfera_medicines_pipeline 2025-01-01
# or, on a schedule:
airflow scheduler
airflow webserver -p 8080
```
