"""A failed collection must not displace a previous delivery."""

import sys

import pytest

import main


def test_incomplete_capture(tmp_path, monkeypatch):
    previous = tmp_path / "data/raw/products_raw.csv"
    previous.parent.mkdir(parents=True)
    previous.write_text("retained")

    def offline(*args, **kwargs):
        raise main.scraper.requests.ConnectionError("offline")

    monkeypatch.setattr(main.scraper.requests, "get", offline)
    monkeypatch.setattr(sys, "argv", ["main.py", "--output", str(tmp_path)])
    with pytest.raises(SystemExit, match="Incomplete"):
        main.main()
    assert previous.read_text() == "retained"
    assert (
        "offline"
        in next(tmp_path.glob(".runs/*/reports/failed_requests.csv")).read_text()
    )
