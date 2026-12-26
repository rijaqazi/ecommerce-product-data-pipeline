from pathlib import Path

import pytest

from src.scraper import detail


@pytest.fixture
def raw():
    return detail(
        Path(__file__).with_name("product.html").read_bytes(),
        "https://books.toscrape.com/catalogue/sample/index.html",
    )
