# E-commerce product data pipeline

A retail analyst needs to filter books by price, compare categories and find titles running low on stock. This Python pipeline turns a paginated catalogue into a searchable Excel workbook, a clean CSV and a SQLite database. Every record links back to its product page.

**1,000 products** · **50 listing pages** · **50 category labels** · **19 offline tests**

## Excel workbook

### 1. Executive Summary

![Excel dashboard showing price range, inventory, category mix and rating distribution](docs/screenshots/04_excel_dashboard.png)

### 2. Product Catalogue

The first 14 of 1,000 products, with prices in GBP, stock counts and links back to the source. Select the image to inspect all 11 columns at full size.

![Product Catalogue worksheet showing the first 14 products](docs/screenshots/08_catalogue.png)

### 3. Data Quality

![Data Quality worksheet with pass rates and missing and invalid counts by field](docs/screenshots/05_data_quality_report.png)

### 4. Data Dictionary

![Data Dictionary worksheet with examples, field types and validation rules](docs/screenshots/09_dictionary.png)

## From a product page to a sortable row

<table>
<tr>
<td width="36%"><a href="https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html"><img src="docs/screenshots/01_source.jpg" alt="A Light in the Attic on Books to Scrape"></a></td>
<td>

**A Light in the Attic** · Poetry

The listing card shortens the title. The detail page provides the full name, a stable UPC and the exact number of available copies.

| Source | Stored value |
|---|---|
| £51.77 | 51.77 and GBP |
| In stock (22 available) | In Stock and 22 units |
| Three | 3 out of 5 |
| UPC | `a897fe39b1053632` |

Separating status from quantity makes it possible to find available books with three or fewer copies. The [inventory query](sql/business_queries.sql) returns **308 titles** in this snapshot.

</td>
</tr>
</table>

**Raw capture** · Selected fields from the first eight products

![Raw prices, stock descriptions and ratings](docs/screenshots/02_raw_dataset.png)

**After cleaning** · The same products with numeric prices, stock counts and ratings

![Normalised rows ready for filtering](docs/screenshots/03_cleaned_dataset.png)

## What the checks found

All 1,000 rows passed the structural rules. No required values were missing, no duplicate UPCs or product URLs were found, and all requests completed successfully. The CSV, workbook and SQLite table matched across all 11 fields.

**219 titles still need a category review.** The source groups 152 titles under “Default” and 67 under “Add a Comment”. Both labels are present and technically valid. A merchandising analyst would need to classify those books before using the category mix for purchasing decisions. The pipeline preserves the original labels for review.

[Field dictionary](docs/data_dictionary.md) · [SQL category counts](docs/screenshots/06_sqlite_query_results.png)

## Reproduce the results

The repository includes the [raw snapshot](data/raw/products_raw.csv) and its [capture metadata](data/raw/capture.json). Rebuild the reports without contacting the site. Use Python 3.10 or newer from the project root.

~~~bash
python -m venv .venv
~~~

Activate with `.\.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` on macOS and Linux.

~~~bash
python -m pip install -r requirements.txt
python main.py --from-raw
python -m pytest -q
~~~

<details>
<summary>Windows setup with uv if Python is missing from PATH</summary>

~~~powershell
uv venv --python 3.12
uv pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py --from-raw
.\.venv\Scripts\python.exe -m pytest -q --basetemp=".pytest-temp-$([guid]::NewGuid())"
~~~

The unique temporary folder avoids permission conflicts with older pytest runs.

</details>

<details>
<summary>Offline run and test results</summary>

![Report rendered from the offline rebuild and pytest output](docs/screenshots/07_verification.jpg)

</details>

### Collect fresh data

| Command | Result |
|---|---|
| `python main.py --max-pages 2` | Collect a small sample under `preview/` |
| `python main.py --output runs/latest` | Collect the full catalogue separately |
| `python main.py` | Refresh the snapshot and local exports in place |

Generated files stay local. Open `deliverables/product_catalogue.xlsx` for the dashboard, use `data/processed/products_cleaned.csv` for imports or run the [seven SQL queries](sql/business_queries.sql) against `deliverables/products.db`. The `reports/` folder contains field counts, rejected rows with reasons and request failures.

## How the pipeline works

1. [Collect](src/scraper.py) with Requests and BeautifulSoup. Follow next-page links, check robots.txt, space requests and retry transient failures.
2. [Clean](src/cleaner.py) prices, ratings, stock descriptions, timestamps and links while preserving the raw capture.
3. [Validate](src/validator.py) field types, ranges and stock consistency. Keep the first valid record for each UPC and URL.
4. [Publish](main.py) through Pandas, OpenPyXL and SQLite. A failed request or incomplete page count keeps the previous full export in place.

This independent portfolio project uses [Books to Scrape](https://books.toscrape.com/), a practice website with randomly assigned prices and ratings. The findings describe the included snapshot. Another catalogue would need its own access review, selectors and validation rules.
