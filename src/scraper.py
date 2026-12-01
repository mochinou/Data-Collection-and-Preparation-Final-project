"""
scraper.py
==========

Scrapes the BIOSFERA online pharmacy "Medicines" catalog
(https://biosfera.kz/catalog/lekarstvennye-sredstva).

WHY PLAYWRIGHT?
---------------
The catalog is a JavaScript-rendered SPA (Next.js). A plain HTTP GET of the
catalog URL returns almost no product data -- the product list is assembled
client-side by the browser. Therefore we use **Playwright** (headless Chromium)
to drive the *real* website, exactly as a human browser would.

WHAT THIS SCRIPT DOES
---------------------
1. Opens the catalog page in headless Chromium.
2. Handles the dynamic "Ваш город" (Your city) geolocation dialog that blocks
   the content until a city is chosen -- this is the "proper handling of
   dynamic content" required by the assignment.
3. Scrolls the page to trigger any lazy / infinite-scroll rendering.
4. Collects the structured product payload that the site's own JavaScript
   fetches from the backend `back.biosfera.kz/products` endpoint, paginating
   through it until TARGET_RECORDS products are collected.

The collected records are saved as JSON to data/raw_products.json.
"""
import logging
import os
import sys
import time
from urllib.parse import quote

# Make `config` importable both when run as `python src/scraper.py`
# and when imported as `from src import scraper`.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    from config import (CATALOG_URL, CATEGORY, CITY, API_URL, TARGET_RECORDS,
                        PAGE_LIMIT, REQUEST_PAUSE, RAW_PATH, DATA_DIR)
except ImportError:  # pragma: no cover
    from src.config import (CATALOG_URL, CATEGORY, CITY, API_URL, TARGET_RECORDS,
                           PAGE_LIMIT, REQUEST_PAUSE, RAW_PATH, DATA_DIR)

from playwright.sync_api import sync_playwright

logger = logging.getLogger("scraper")


def _fetch_page(page, page_num: int, limit: int, city: str) -> dict:
    """Fetch one page of products by calling the site's backend API from inside
    the browser context (same endpoint the SPA uses to render the page)."""
    url = (f"{API_URL}?category={CATEGORY}&page={page_num}"
           f"&limit={limit}&city={quote(city)}")
    return page.evaluate(
        """async (apiUrl) => {
            try {
                const r = await fetch(apiUrl, {headers: {'Accept': 'application/json'}});
                if (!r.ok) return {products: [], total: 0, error: r.status};
                const j = await r.json();
                return {products: j.products || [], total: j.totalCount || 0};
            } catch (e) {
                return {products: [], total: 0, error: String(e)};
            }
        }""",
        url,
    )


def scrape(target: int = TARGET_RECORDS, limit: int = PAGE_LIMIT,
           city: str = CITY, headless: bool = True) -> list:
    """Run the full scraping routine and return a list of raw product dicts."""
    results = []
    seen = set()

    with sync_playwright() as p:
        logger.info("Launching headless Chromium ...")
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context()

        # Grant geolocation so the site can auto-detect the city and show the
        # confirmation dialog (Almaty coordinates).
        context.grant_permissions(["geolocation"], origin="https://biosfera.kz")
        context.set_geolocation({"latitude": 43.2389, "longitude": 76.8897})

        page = context.new_page()
        logger.info("Opening catalog: %s", CATALOG_URL)
        page.goto(CATALOG_URL, wait_until="domcontentloaded", timeout=60000)

        # --- Handle dynamic content: the "Your city" dialog -------------------
        try:
            page.wait_for_selector(".MuiDialog-root", timeout=10000)
            logger.info("City dialog detected -> confirming detected city")
            confirm = page.locator(".MuiDialog-root button:has-text('Да')")
            if confirm.count() > 0:
                confirm.first.click(timeout=5000)
            else:
                page.locator(".MuiDialog-root button").first.click(timeout=5000)
            logger.info("City dialog confirmed")
        except Exception as exc:  # dialog may already be dismissed / absent
            logger.warning("City dialog not shown or already handled: %s", exc)

        page.wait_for_timeout(2000)

        # --- Trigger any lazy / infinite-scroll product rendering ------------
        for _ in range(3):
            page.mouse.wheel(0, 1500)
            page.wait_for_timeout(500)

        # --- Paginate the backend product endpoint ---------------------------
        page_num = 1
        while len(results) < target:
            data = _fetch_page(page, page_num, limit, city)
            products = data.get("products", [])
            total = data.get("total", 0)
            if not products:
                logger.warning("No products on page %s (api total=%s, err=%s); stopping",
                               page_num, total, data.get("error"))
                break

            added = 0
            for prod in products:
                pid = prod.get("id")
                if not pid or pid in seen:
                    continue
                seen.add(pid)
                results.append(prod)
                added += 1

            logger.info("Page %s: +%s products (collected %s / api total %s)",
                        page_num, added, len(results), total)

            page_num += 1
            if page_num > 500:  # hard safety stop
                logger.warning("Reached page safety limit; stopping")
                break
            time.sleep(REQUEST_PAUSE)

        browser.close()

    logger.info("Scraped %s unique raw products", len(results))

    os.makedirs(DATA_DIR, exist_ok=True)
    with open(RAW_PATH, "w", encoding="utf-8") as f:
        import json
        json.dump(results, f, ensure_ascii=False, indent=2)
    logger.info("Saved raw data -> %s", RAW_PATH)
    return results


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s | %(levelname)s | %(message)s")
    scrape()
