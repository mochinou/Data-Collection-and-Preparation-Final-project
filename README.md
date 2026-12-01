# Final Project — BIOSFERA Medicines Catalog Pipeline

**Group member:** Nurlan Shynggyskhan
**Selected website:** [biosfera.kz — «Лекарственные средства» (Medicines)](https://biosfera.kz/catalog/lekarstvennye-sredstva)

---

## 1. Website description

[BIOSFERA](https://biosfera.kz) is one of the largest online pharmacies in
Kazakhstan. The selected page is the **Medicines** category
(`/catalog/lekarstvennye-sredstva`), which lists tens of thousands of
pharmaceutical products (the backend reports **16,429** items in this category).

The site is a **JavaScript-rendered Single Page Application (Next.js)**. A plain
HTTP request to the catalog URL returns almost no product data — the product
list is assembled **client-side** by the browser, after it confirms the visitor's
city through a *"Ваш город"* (Your city) geolocation dialog and then fetches
product data from the backend API `https://back.biosfera.kz/products`. This makes
it a perfect fit for the assignment's requirement of a **dynamic, JS-rendered
website that requires a real browser to scrape**.

## 2. Project structure

```
project/
│
├── README.md              # this file
├── requirements.txt       # python dependencies
├── airflow_dag.py         # Apache Airflow DAG (scrape -> clean -> load)
├── run_pipeline.py        # convenience runner (no Airflow needed)
│
├── src/
│   ├── __init__.py
│   ├── config.py          # shared paths / constants
│   ├── scraper.py         # Playwright scraper (dynamic-site handling)
│   ├── cleaner.py         # cleaning / preprocessing
│   ├── loader.py          # SQLite loader + schema
│   └── schema.sql         # standalone table-creation SQL script
│
├── data/
│   ├── raw_products.json  # scraped, un-cleaned data
│   ├── cleaned_products.csv
│   └── output.db          # final SQLite database
│
└── airflow_home/          # Airflow metadata DB + logs (created at runtime)
```

## 3. How to run the scraping

### Prerequisites
```bash
pip install -r requirements.txt
playwright install chromium      # download the headless browser once
```

### Option A — run everything manually (no Airflow)
```bash
python run_pipeline.py
```
This executes `scrape → clean → load` in sequence and prints a summary.

### Option B — run the scraper alone
```bash
python -m src.scraper     # or: python src/scraper.py
```
Raw records are written to `data/raw_products.json`.

The scraper:
1. launches **headless Chromium** (Playwright),
2. opens the catalog URL,
3. **handles the dynamic city dialog** (`Ваш город` → click `Да`),
4. scrolls to trigger any lazy loading,
5. collects the product payload the site's own JS fetches, paginating until
   `TARGET_RECORDS` (default **1200**) products are collected.

## 4. How to run Apache Airflow

```bash
export AIRFLOW_HOME=$(pwd)/airflow_home
airflow db migrate                       # initialise the metadata database
# make the DAG visible to Airflow (symlink or copy it into the dags folder)
mkdir -p $AIRFLOW_HOME/dags
ln -s $(pwd)/airflow_dag.py $AIRFLOW_HOME/dags/airflow_dag.py

# run the scheduler + webserver (background) OR test a single run:
airflow dags test biosfera_medicines_pipeline 2025-01-01
```

* **Schedule:** `@daily` → at most **once every 24 hours** (requirement met).
* **Retries:** 3 with a 5-minute `retry_delay`.
* **Logging:** each task logs through the Airflow task logger; full logs are
  stored under `airflow_home/logs/`.

To run on a schedule, start the components:
```bash
airflow scheduler
airflow webserver -p 8080
```

## 5. Expected output

After a successful run you should have:

| Artifact | Description |
|----------|-------------|
| `data/raw_products.json` | ~1200 raw product records from the live site |
| `data/cleaned_products.csv` | cleaned, de-duplicated records |
| `data/output.db` | SQLite DB with the `products` table |

**Example DB contents (verified run):**

```
ROW COUNT : 1232
price min / max / avg : 20 / 301450 / ~4139 KZT
prescription items    : 399
made in Kazakhstan     : 150
discounted items      : 35
duplicate ids         : 0
null titles           : 0
```

The SQLite table `products` contains fields such as `id, guid, title, title_kz,
price, base_price, discount_percent, category, is_prescription,
made_in_kazakhstan, is_best_seller, available, balance_available,
purchase_count, available_cities_count, created_at`, etc. See `src/schema.sql`
for the full typed schema.

## 6. Data cleaning steps

Implemented in `src/cleaner.py`:
1. **De-duplication** by product `id`.
2. **Drop invalid rows** — remove records missing a title or with a
   non-positive price.
3. **Text normalization** — trim, collapse whitespace, normalize unicode
   spaces (e.g. non-breaking spaces).
4. **Type conversion** — `price` / `base_price` → `INTEGER`; boolean flags →
   `0/1`.
5. **Derived field** — `discount_percent` computed from `base_price` and
   `price` when a product is discounted.
6. **Missing-value handling** — `NaN` → `NULL`, sensible defaults for counts.

## 7. Notes / troubleshooting

* The site requires a **city** before showing products. The scraper handles the
  geolocation dialog automatically; if your environment blocks geolocation, the
  code still confirms the visible dialog so the pipeline proceeds.
* The backend caps pagination at **50 items per page**; the scraper paginates
  automatically.
* All file paths are resolved relative to the project root, so the code works
  whether you run it from the project folder, via `run_pipeline.py`, or from
  inside Airflow.
