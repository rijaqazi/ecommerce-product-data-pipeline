import sqlite3
from contextlib import closing

from openpyxl import load_workbook

from src import database, exporter, validator


def test_database(raw, tmp_path):
    path = tmp_path / "test.db"
    rows = validator.validate([raw])[0]
    for _ in range(2):
        database.save(path, rows)
    with closing(sqlite3.connect(path)) as db:
        assert db.execute("select count(*) from products").fetchone() == (1,)


def test_workbook(raw, tmp_path):
    path = tmp_path / "test.xlsx"
    rows, _, stats = validator.validate([raw])
    exporter.workbook(
        path,
        rows,
        dict(stats, scope="Test", pages=1, failed_requests=0, end=raw["extracted_at"]),
    )
    wb = load_workbook(path)
    assert len(wb.sheetnames) == 4
    assert len(wb.active._charts) == 3
    assert wb.worksheets[1]["D2"].value == 51.77
    assert wb.worksheets[1]["I2"].hyperlink.target == raw["product_url"]
    wb.close()
