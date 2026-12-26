from src.cleaner import clean


def test_conversions(raw):
    r = clean(raw)
    assert (r["price"], r["currency"], r["rating"]) == (51.77, "GBP", 3)
    assert (r["availability"], r["stock_quantity"]) == ("In Stock", 22)
    assert r["category"] == "Travel"
    assert r["product_name"] == "A test & a title"
    assert r["image_url"] == "https://books.toscrape.com/media/test.jpg"


def test_sold_out(raw):
    r = clean(dict(raw, availability="Out of stock", stock_quantity="Out of stock"))
    assert r["stock_quantity"] == 0 and r["availability"] == "Out of Stock"
