# Product fields

Field | Meaning | Type | Example | Required | Rule
---|---|---|---|---|---
product_id | Catalogue UPC | Text | a897fe39b1053632 | Yes | 16 hex characters
product_name | Full title | Text | A Light in the Attic | Yes | Nonblank
category | Breadcrumb category | Text | Poetry | Yes | Nonblank, title case
price | Unit price including tax | Decimal | 51.77 | Yes | GBP, zero or above
currency | Price currency | Text | GBP | Yes | GBP
availability | Stock status | Text | In Stock | Yes | In Stock or Out of Stock
stock_quantity | Available units | Integer | 22 | Yes | Zero or above
rating | Star rating | Integer | 3 | Yes | 1 to 5
product_url | Product page | URL | https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html | Yes | Unique HTTP(S) URL
image_url | Cover image link | URL | https://books.toscrape.com/media/cache/fe/72/fe72f0532301ec28892ae79a629a293c.jpg | No | HTTP(S) URL
extracted_at | Detail retrieval time | Timestamp | 2026-12-26T16:01:31+00:00 | Yes | ISO 8601 UTC
