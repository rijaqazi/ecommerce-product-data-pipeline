"""Catalogue traversal and raw capture."""

import csv
import json
import logging
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

import config as c


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def detail(html: bytes, url: str) -> dict:
    soup = BeautifulSoup(html, "html.parser", from_encoding="utf-8")
    fields = {r.th.text: r.td.text for r in soup.select("table tr") if r.th and r.td}

    def value(css):
        tag = soup.select_one(css)
        return tag.text if tag else ""

    price = fields.get("Price (incl. tax)", "")
    rating = soup.select_one(".star-rating")
    img = soup.select_one(".carousel-inner img")
    return dict(
        product_id=fields.get("UPC", ""),
        product_name=value("h1"),
        category=value(".breadcrumb li:nth-last-child(2) a"),
        price=price,
        currency=price[:1],
        availability=fields.get("Availability", ""),
        stock_quantity=fields.get("Availability", ""),
        rating=" ".join(rating["class"][1:]) if rating else "",
        product_url=url,
        image_url=img.get("src", "") if img else "",
        extracted_at=now(),
    )


def listing(html: bytes, url: str) -> tuple:
    soup = BeautifulSoup(html, "html.parser")
    nxt = soup.select_one("li.next a")
    count = soup.select_one("form.form-horizontal strong")
    return (
        [urljoin(url, a["href"]) for a in soup.select("article.product_pod h3 a")],
        urljoin(url, nxt["href"]) if nxt else "",
        int(count.text) if count else None,
    )


def crawl(root, limit=None) -> dict:
    """Throttle all workers together and checkpoint each listing page."""
    raw = root / "data/raw"
    raw.mkdir(parents=True, exist_ok=True)
    meta = dict(start=now(), pages=0, failures=[], limit=limit, expected=None)
    lock = threading.Lock()
    local = threading.local()
    robot = RobotFileParser()
    agent = "CatalogueAudit"
    delay = c.DELAY

    def get(url):
        if urlsplit(url).netloc != urlsplit(c.BASE).netloc or not robot.can_fetch(
            agent, url
        ):
            raise ValueError("Restricted URL")
        if not hasattr(local, "session"):
            local.session = requests.Session()
        for i in range(c.RETRIES + 1):
            with lock:
                time.sleep(delay)
            try:
                r = local.session.get(
                    url,
                    timeout=c.TIMEOUT,
                    headers={"User-Agent": agent},
                    allow_redirects=False,
                )
                if r.status_code != 200:
                    raise requests.HTTPError(str(r.status_code), response=r)
                logging.info("OK %s", url)
                return r.content
            except requests.RequestException as e:
                logging.warning("%s %s", url, e)
                if i == c.RETRIES or (
                    e.response is not None
                    and e.response.status_code < 500
                    and e.response.status_code != 429
                ):
                    raise
                time.sleep(
                    max(
                        2**i,
                        int(e.response.headers.get("Retry-After", 0))
                        if e.response is not None
                        else 0,
                    )
                )

    def fail(url, e):
        logging.error("%s %s", url, e)
        meta["failures"].append(dict(url=url, error=str(e)))

    def product(url):
        try:
            return detail(get(url), url)
        except Exception as e:
            fail(url, e)

    url = c.BASE
    seen = set()
    writer = None
    try:
        rules = requests.get(
            urljoin(url, "/robots.txt"), timeout=c.TIMEOUT, allow_redirects=False
        )
        if rules.status_code not in (200, 404):
            raise ValueError("Cannot verify robots.txt")
        robot.parse(rules.text.splitlines() if rules.ok else [])
        delay = max(delay, robot.crawl_delay(agent) or 0)
        with (
            (raw / "products_raw.csv").open("w", newline="", encoding="utf-8-sig") as f,
            ThreadPoolExecutor(c.WORKERS) as pool,
        ):
            while url and (not limit or len(seen) < limit):
                if url in seen:
                    raise ValueError("Pagination loop")
                seen.add(url)
                links, url_next, count = listing(get(url), url)
                if not links:
                    raise ValueError("Empty listing")
                if not meta["pages"]:
                    meta["expected"] = count
                for row in pool.map(product, links):
                    if row:
                        if not writer:
                            writer = csv.DictWriter(f, fieldnames=row)
                            writer.writeheader()
                        writer.writerow(row)
                f.flush()
                meta["pages"] += 1
                print("Processed page", len(seen), flush=True)
                url = url_next
    except Exception as e:
        fail(url, e)
    if not writer:
        (raw / "products_raw.csv").touch()
    meta["end"] = now()
    (raw / "capture.json").write_text(json.dumps(meta, indent=2))
    return meta
