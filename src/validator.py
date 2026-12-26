"""Count empty and malformed fields independently of row rejection."""

import math
import re
from collections import Counter
from datetime import datetime
from urllib.parse import urlsplit

from .cleaner import clean


def valid_url(value: str) -> bool:
    try:
        p = urlsplit(value)
        return bool(
            p.scheme in ("http", "https")
            and p.hostname
            and "." in p.hostname
            and not re.search(r"\s", value)
        )
    except ValueError:
        return False


def utc(value):
    try:
        return (
            value.endswith("+00:00")
            and datetime.fromisoformat(value).tzinfo is not None
        )
    except ValueError:
        return False


RULES = {
    "product_id": (
        "Text",
        "Catalogue UPC",
        "16 hex characters",
        lambda x: bool(re.fullmatch("[a-fA-F0-9]{16}", x)),
    ),
    "product_name": ("Text", "Full title", "Nonblank", bool),
    "category": ("Text", "Breadcrumb category", "Nonblank, title case", bool),
    "price": (
        "Decimal",
        "Unit price including tax",
        "GBP, zero or above",
        lambda x: isinstance(x, float) and math.isfinite(x) and x >= 0,
    ),
    "currency": ("Text", "Price currency", "GBP", lambda x: x == "GBP"),
    "availability": (
        "Text",
        "Stock status",
        "In Stock or Out of Stock",
        lambda x: x in ("In Stock", "Out of Stock"),
    ),
    "stock_quantity": (
        "Integer",
        "Available units",
        "Zero or above",
        lambda x: isinstance(x, int) and x >= 0,
    ),
    "rating": (
        "Integer",
        "Star rating",
        "1 to 5",
        lambda x: isinstance(x, int) and 1 <= x <= 5,
    ),
    "product_url": ("URL", "Product page", "Unique HTTP(S) URL", valid_url),
    "image_url": ("URL", "Cover image link", "HTTP(S) URL", valid_url),
    "extracted_at": ("Timestamp", "Detail retrieval time", "ISO 8601 UTC", utc),
}


def validate(rows: list) -> tuple:
    good, bad = [], []
    missing = Counter(dict.fromkeys(RULES, 0))
    invalid = missing.copy()
    ids, urls = set(), set()
    duplicates = 0
    for raw in rows:
        r = clean(raw)
        issues = []
        for k, (*_, check) in RULES.items():
            if r[k] == "":
                missing[k] += 1
                if k != "image_url":
                    issues.append("missing " + k)
            elif not check(r[k]):
                invalid[k] += 1
                issues.append("invalid " + k)
        if isinstance(r["stock_quantity"], int) and (
            r["availability"] == "In Stock"
        ) != (r["stock_quantity"] > 0):
            issues.append("availability conflicts with quantity")
            invalid["availability"] += int(
                r["availability"] in ("In Stock", "Out of Stock")
            )
        dup = [k for k, s in [("product_id", ids), ("product_url", urls)] if r[k] in s]
        if dup:
            duplicates += 1
            issues.append("duplicate " + ", ".join(dup))
        if issues:
            bad.append(dict(raw, reasons=" | ".join(issues)))
        else:
            good.append(r)
            ids.add(r["product_id"])
            urls.add(r["product_url"])
    n = len(rows)
    return (
        good,
        bad,
        dict(
            extracted=n,
            valid=len(good),
            rejected=len(bad),
            duplicates=duplicates,
            missing=dict(missing),
            invalid=dict(invalid),
            completeness=1 - sum(missing.values()) / (n * len(RULES)) if n else 0,
            pass_rate=len(good) / n if n else 0,
        ),
    )
