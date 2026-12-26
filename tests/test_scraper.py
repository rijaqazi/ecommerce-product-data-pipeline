from src.scraper import listing


def test_navigation():
    html = b'<article class="product_pod"><h3><a href="one/">One</a></h3></article><li class="next"><a href="page-2.html">next</a></li>'
    assert listing(html, "https://example.org/catalogue/page-1.html") == (
        ["https://example.org/catalogue/one/"],
        "https://example.org/catalogue/page-2.html",
        None,
    )
    assert not listing(b"<html></html>", "https://example.org/")[1]
