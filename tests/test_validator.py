import pytest

from src.validator import validate


@pytest.mark.parametrize(
    "field,value",
    [
        ("product_name", " "),
        ("category", ""),
        ("rating", "6"),
        ("price", "-2"),
        ("price", "free"),
        ("stock_quantity", "-1"),
        ("stock_quantity", "0"),
        ("currency", "USD"),
        ("product_url", "javascript:test"),
        ("extracted_at", "today"),
        ("product_id", "?"),
    ],
)
def test_rejected(raw, field, value):
    raw[field] = value
    good, bad, s = validate([raw])
    assert not good and bad[0]["reasons"] and s["rejected"] == 1


def test_duplicates(raw):
    good, bad, s = validate([raw, raw, dict(raw, product_id="abcd1234abcd1234")])
    assert len(good) == 1 and len(bad) == s["duplicates"] == 2


def test_optional(raw):
    assert validate([dict(raw, image_url="")])[2]["pass_rate"] == 1
