"""Source-specific conversions. Leave unrecognised values visible for review."""

import re
from datetime import datetime, timezone
from urllib.parse import urljoin

RATINGS = dict(zip("one two three four five".split(), range(1, 6)))


def clean(raw: dict) -> dict:
    r = {k: " ".join((v or "").split()) for k, v in raw.items()}
    r["category"] = r["category"].title()
    price = r["price"].replace("Â£", "£").removeprefix("£").strip()
    if re.fullmatch(r"-?\d+(?:\.\d{1,2})?", price):
        r["price"] = float(price)
    if r["currency"] in ("Â£", "£"):
        r["currency"] = "GBP"
    r["rating"] = RATINGS.get(r["rating"].lower(), r["rating"])
    if r["rating"] in list("12345"):
        r["rating"] = int(r["rating"])
    match = re.fullmatch(
        r"(In stock|Out of stock)(?: \((-?\d+) available\))?", r["availability"], re.I
    )
    if match:
        r["availability"] = match[1].title().replace(" Of ", " of ")
    amount = re.fullmatch(
        r"(?:(?:In stock|Out of stock) \()?(-?\d+)(?: available\))?",
        r["stock_quantity"],
        re.I,
    )
    if amount:
        r["stock_quantity"] = int(amount[1])
    elif r["stock_quantity"].lower() == "out of stock":
        r["stock_quantity"] = 0
    if r["image_url"]:
        try:
            r["image_url"] = urljoin(r["product_url"], r["image_url"])
        except ValueError:
            pass
    try:
        dt = datetime.fromisoformat(r["extracted_at"].replace("Z", "+00:00"))
        if dt.utcoffset() is not None:
            r["extracted_at"] = dt.astimezone(timezone.utc).isoformat()
    except ValueError:
        pass
    return r
