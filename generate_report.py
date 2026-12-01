"""
generate_report.py
Builds report.pdf -- the formal final-project report with a title page.
Run:  python generate_report.py
"""
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle, PageBreak, ListFlowable, ListItem)

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=16, spaceAfter=10,
                    textColor=colors.HexColor("#0b5d9c"))
H2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13, spaceBefore=10,
                    spaceAfter=6, textColor=colors.HexColor("#0b5d9c"))
BODY = ParagraphStyle("BODY", parent=styles["BodyText"], fontSize=10.5,
                      leading=15, alignment=TA_LEFT, spaceAfter=6)
CENTER = ParagraphStyle("CENTER", parent=BODY, alignment=TA_CENTER)
SMALL = ParagraphStyle("SMALL", parent=BODY, fontSize=9, textColor=colors.grey)
CODE = ParagraphStyle("CODE", parent=styles["Code"], fontSize=9, leading=12,
                      backColor=colors.HexColor("#f4f4f4"), leftIndent=6,
                      rightIndent=6, spaceAfter=6)

story = []

# ---------------------------------------------------------------- Title page
story.append(Spacer(1, 3.5 * cm))
story.append(Paragraph("FINAL PROJECT REPORT", ParagraphStyle(
    "T", parent=H1, alignment=TA_CENTER, fontSize=22, spaceAfter=14)))
story.append(Paragraph(
    "Building a Mini Data Pipeline &laquo;From Website to Database&raquo;<br/>"
    "for the BIOSFERA Online Pharmacy Medicines Catalog",
    ParagraphStyle("ST", parent=CENTER, fontSize=14, leading=20, spaceAfter=24)))
story.append(Spacer(1, 0.6 * cm))

meta = [
    ["Discipline", "Data Engineering / Web Scraping — Final Project"],
    ["Student", "Nurlan Shynggyskhan"],
    ["Selected website", "biosfera.kz — «Лекарственные средства» (Medicines)"],
    ["Tools", "Python · Playwright · Pandas · SQLite3 · Apache Airflow"],
    ["Submission date", "2026-12-01"],
]
t = Table(meta, colWidths=[4.2 * cm, 11.3 * cm])
t.setStyle(TableStyle([
    ("FONT", (0, 0), (-1, -1), "Helvetica", 10.5),
    ("FONT", (0, 0), (0, -1), "Helvetica-Bold", 10.5),
    ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#0b5d9c")),
    ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
    ("LINEBELOW", (0, 0), (-1, -2), 0.4, colors.HexColor("#dddddd")),
]))
story.append(t)
story.append(PageBreak())

# ---------------------------------------------------------------- Sections
def h1(txt): story.append(Paragraph(txt, H1))
def h2(txt): story.append(Paragraph(txt, H2))
def p(txt): story.append(Paragraph(txt, BODY))
def code(txt): story.append(Paragraph(txt.replace("\n", "<br/>"), CODE))

h1("1. Objectives")
p("The goal of this project is to build a complete, automated mini data pipeline "
  "that moves data <b>from a dynamic website to a database</b>. The assignment required:")
items = [
    "Scrape a JavaScript-rendered, dynamic website (infinite-scroll / client-side product lists) using <b>Selenium or Playwright</b>.",
    "Clean and preprocess the collected data (de-duplication, missing-value handling, text normalization, type conversion).",
    "Store the processed dataset into a <b>SQLite3</b> table with a clear schema.",
    "Automate the whole workflow with <b>Apache Airflow</b>, scheduled at most once per day, including logging and retries, with at least one proven successful run.",
]
story.append(ListFlowable([ListItem(Paragraph(x, BODY)) for x in items],
                          bulletType="bullet", leftIndent=12))
p("The final deliverable demonstrates understanding of data extraction, cleaning, "
  "storage, and task orchestration.")

h1("2. Selected Website")
p("The chosen site is the <b>Medicines</b> catalog of <b>BIOSFERA</b> "
  "(biosfera.kz) — one of the biggest online pharmacies in Kazakhstan:")
code("https://biosfera.kz/catalog/lekarstvennye-sredstva")
p("<b>Why this site satisfies the &laquo;dynamic / JavaScript-rendered&raquo; requirement:</b>")
items = [
    "The catalog is a <b>Next.js Single Page Application</b>. A static HTTP GET of the page returns only the page shell — <b>no product data</b> is present in the initial HTML.",
    "Products are loaded <b>client-side</b>: after the browser confirms the visitor's city through a &laquo;Ваш город&raquo; (Your city) geolocation dialog, the front-end fetches product data from the backend JSON API <font face='Courier'>https://back.biosfera.kz/products?category=lekarstvennye-sredstva&amp;page=…&amp;limit=…</font>.",
    "The backend reports <b>16,429</b> products in this single category — far more than the required 200-record minimum after cleaning.",
]
story.append(ListFlowable([ListItem(Paragraph(x, BODY)) for x in items],
                          bulletType="bullet", leftIndent=12))
p("Because the content only appears after JavaScript execution and user interaction, "
  "a real browser-automation tool is mandatory — fulfilling the assignment's core constraint.")

h1("3. Methodology")
p("The pipeline follows a classic <b>extract → transform → load (ETL)</b> pattern, "
  "orchestrated by Airflow:")
code("Playwright (headless Chromium)\n"
     "   → data/raw_products.json\n"
     "   → cleaner.py  (dedupe, normalize, type-cast)\n"
     "   → data/cleaned_products.csv\n"
     "   → loader.py  →  SQLite  data/output.db  (table: products)")

h2("3.1 Data collection (scraper.py — Playwright)")
items = [
    "Launch <b>headless Chromium</b> via Playwright's synchronous API.",
    "Navigate to the catalog URL and wait for the DOM.",
    "<b>Dynamic-content handling:</b> detect and confirm the &laquo;Ваш город&raquo; geolocation dialog by clicking the <b>Да</b> (Yes) button, granting geolocation permissions so the city (Almaty) is auto-detected.",
    "Scroll the page to trigger any lazy / infinite-scroll rendering.",
    "Collect the structured product payload the site's own JavaScript consumes, paginating the backend endpoint until the configured target (default 1200 raw products) is reached.",
]
story.append(ListFlowable([ListItem(Paragraph(x, BODY)) for x in items],
                          bulletType="bullet", leftIndent=12))

h2("3.2 Cleaning & preprocessing (cleaner.py)")
items = [
    "<b>Remove duplicates</b> by product <font face='Courier'>id</font>.",
    "<b>Handle missing values</b> — drop rows missing a title or with a non-positive price; convert NaN to NULL; default counts to 0.",
    "<b>Normalize text</b> — trim, collapse internal whitespace, normalize unicode (non-breaking) spaces.",
    "<b>Type conversions</b> — price / base_price → INTEGER; boolean flags → 0/1.",
    "<b>Derive</b> discount_percent from base_price and price when a product is discounted.",
]
story.append(ListFlowable([ListItem(Paragraph(x, BODY)) for x in items],
                          bulletType="bullet", leftIndent=12))

h2("3.3 Storage (loader.py + schema.sql)")
p("A clear, typed <b>SQLite schema</b> (<font face='Courier'>products</font> table) is "
  "created with <font face='Courier'>CREATE TABLE IF NOT EXISTS</font>. Cleaned rows are "
  "inserted with <font face='Courier'>INSERT OR REPLACE</font> (idempotent re-runs). The "
  "standalone <font face='Courier'>src/schema.sql</font> script documents the schema.")

h2("3.4 Automation (airflow_dag.py)")
p("A DAG <font face='Courier'>biosfera_medicines_pipeline</font> with three "
  "<font face='Courier'>PythonOperator</font> tasks: <b>scrape → clean → load</b>.")
items = [
    "<b>Schedule @daily</b> → runs at most once every 24 hours.",
    "<b>Retries:</b> 3 attempts with a 5-minute retry_delay.",
    "<b>Logging:</b> every task logs through the Airflow task logger; logs are persisted under airflow_home/logs/.",
]
story.append(ListFlowable([ListItem(Paragraph(x, BODY)) for x in items],
                          bulletType="bullet", leftIndent=12))

h1("4. Implementation Details")
impl = [
    ["Component", "File", "Responsibility"],
    ["Config", "src/config.py", "Centralized, project-root-aware paths & constants"],
    ["Scraper", "src/scraper.py", "Playwright automation + dynamic dialog handling"],
    ["Cleaner", "src/cleaner.py", "De-duplication, normalization, type casting"],
    ["Loader", "src/loader.py", "SQLite schema creation + bulk insert"],
    ["Orchestrator", "run_pipeline.py", "Manual end-to-end run without Airflow"],
    ["Scheduler", "airflow_dag.py", "Airflow DAG (scrape→clean→load), @daily"],
]
t = Table(impl, colWidths=[3.2 * cm, 4.3 * cm, 8 * cm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0b5d9c")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 10),
    ("FONT", (0, 1), (-1, -1), "Helvetica", 9.5),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cccccc")),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f8fc")]),
    ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
]))
story.append(t)

h1("5. Results")
p("A complete run was executed and verified:")
res = [
    ["Metric", "Value"],
    ["Raw scraped records", "1,232 unique products (target 1,200)"],
    ["After cleaning", "1,232 clean rows (0 removed as dup/empty/invalid)"],
    ["Loaded into SQLite", "1,232 rows in table 'products'"],
    ["Duplicate ids", "0"],
    ["Null / empty titles", "0"],
    ["Price range (KZT)", "20 – 301,450  (avg ≈ 4,139)"],
    ["Prescription items", "399"],
    ["Made in Kazakhstan", "150"],
    ["Discounted items", "35"],
]
t = Table(res, colWidths=[6 * cm, 9.5 * cm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0b5d9c")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 10),
    ("FONT", (0, 1), (-1, -1), "Helvetica", 9.5),
    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cccccc")),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f8fc")]),
    ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
]))
story.append(t)
story.append(Spacer(1, 0.3 * cm))
p("The <b>Apache Airflow DAG was executed successfully</b> "
  "(<font face='Courier'>airflow dags test biosfera_medicines_pipeline 2025-01-01</font>); "
  "all three tasks (<b>scrape</b>, <b>clean</b>, <b>load</b>) finished with state "
  "<b>SUCCESS</b> and the DagRun was recorded as success. Logs clearly show the pipeline "
  "executing end-to-end.")

h2("5.1 Sample records (from products)")
samp = [
    ["id", "title", "price (KZT)", "prescription", "available"],
    ["…d02d847", "Супра Вит Витамин С 850 мг №20 табл.шип.", "1540", "no", "yes"],
    ["…d02d834", "Адаптол 300 мг №20 капс.", "3590", "yes", "yes"],
    ["…d02d84a", "Ароматика 20 мл масло косметическое аргана", "1730", "no", "yes"],
]
t = Table(samp, colWidths=[2.2 * cm, 8.3 * cm, 2.5 * cm, 2 * cm, 2 * cm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0b5d9c")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 9),
    ("FONT", (0, 1), (-1, -1), "Helvetica", 9),
    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cccccc")),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f8fc")]),
    ("TOPPADDING", (0, 0), (-1, -1), 4), ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
]))
story.append(t)

h1("6. Conclusion")
p("The project delivers a fully working, automated pipeline that scrapes a "
  "JavaScript-rendered website with Playwright, cleans and normalizes the data, "
  "stores it in a SQLite database, and orchestrates the whole flow with Apache "
  "Airflow on a daily schedule. It meets all stated requirements: dynamic-site "
  "scraping, proper handling of dynamic content, ≥200 clean records (achieved 1,232), "
  "a clear SQLite schema, and a scheduled, retrying, logged Airflow DAG with a proven "
  "successful run.")

h1("7. How to reproduce")
code("pip install -r requirements.txt\n"
     "playwright install chromium\n\n"
     "# Manual run (no Airflow):\n"
     "python run_pipeline.py\n\n"
     "# Airflow run:\n"
     "export AIRFLOW_HOME=$(pwd)/airflow_home\n"
     "airflow db migrate\n"
     "mkdir -p $AIRFLOW_HOME/dags\n"
     "ln -s $(pwd)/airflow_dag.py $AIRFLOW_HOME/dags/airflow_dag.py\n"
     "airflow dags test biosfera_medicines_pipeline 2025-01-01\n"
     "# or, on a schedule:\n"
     "airflow scheduler\n"
     "airflow webserver -p 8080")

# ---------------------------------------------------------------- Build
doc = SimpleDocTemplate("report.pdf", pagesize=A4,
                        leftMargin=2 * cm, rightMargin=2 * cm,
                        topMargin=2 * cm, bottomMargin=2 * cm,
                        title="Final Project Report — BIOSFERA Pipeline",
                        author="Nurlan Shynggyskhan")
doc.build(story)
print("Wrote report.pdf")
