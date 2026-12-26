"""Refresh the catalogue as a single transaction."""

import sqlite3
from contextlib import closing

from config import ROOT

from .validator import RULES


def save(path, rows: list) -> None:
    with closing(sqlite3.connect(path)) as db, db:
        db.executescript((ROOT / "sql/schema.sql").read_text())
        db.execute("DELETE FROM products")
        db.executemany(
            "INSERT INTO products VALUES (" + ",".join(":" + k for k in RULES) + ")",
            rows,
        )
        assert db.execute("SELECT count(*) FROM products").fetchone()[0] == len(rows)
