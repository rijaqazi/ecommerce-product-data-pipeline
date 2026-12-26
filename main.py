"""Run extraction, validation and staged publication."""

import argparse
import csv
import json
import logging
import shutil
import time
from datetime import datetime
from pathlib import Path

import pandas as pd

import config
from src import database, exporter, scraper, validator


def build(root: Path, start: float) -> dict:
    raw = root / "data/raw"
    meta = json.loads((raw / "capture.json").read_text())
    reports = root / "reports"
    out = root / "deliverables"
    processed = root / "data/processed"
    for folder in (processed, reports, out, root / "docs"):
        folder.mkdir(parents=True, exist_ok=True)
    source = raw / "products_raw.csv"
    with source.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    good, bad, s = validator.validate(rows)

    def write(file, records, fields):
        pd.DataFrame(records, columns=fields).to_csv(
            file, index=False, encoding="utf-8-sig"
        )

    write(reports / "rejected_records.csv", bad, [*validator.RULES, "reasons"])
    write(reports / "failed_requests.csv", meta["failures"], ["url", "error"])
    complete = (
        not meta["limit"]
        and not meta["failures"]
        and len(rows) == meta["expected"]
        and bool(good)
    )
    scope = "Full catalogue" if complete else "Partial capture"
    s.update(
        meta,
        scope=scope,
        failed_requests=len(meta["failures"]),
        capture_seconds=(
            datetime.fromisoformat(meta["end"]) - datetime.fromisoformat(meta["start"])
        ).total_seconds(),
    )
    if good:
        write(processed / "products_cleaned.csv", good, validator.RULES)
        database.save(out / "products.db", good)
        exporter.workbook(out / "product_catalogue.xlsx", good, s)
        dictionary = [
            "# Product fields",
            "",
            "Field | Meaning | Type | Example | Required | Rule",
            "---|---|---|---|---|---",
        ]
        for k, (kind, desc, rule, _) in validator.RULES.items():
            dictionary.append(
                " | ".join(
                    [
                        k,
                        desc,
                        kind,
                        str(good[0][k]).replace("|", "&#124;"),
                        "No" if k == "image_url" else "Yes",
                        rule,
                    ]
                )
            )
        (root / "docs/data_dictionary.md").write_text(
            "\n".join(dictionary) + "\n", encoding="utf8"
        )
    s["execution_seconds"] = round(time.monotonic() - start, 2)
    (reports / "validation_report.json").write_text(
        json.dumps(s, indent=2), encoding="utf8"
    )
    summary = f"""# {scope} | Quality review

{meta["pages"]} listing pages yielded **{len(rows):,} records** against a catalogue total of {meta["expected"]}. We accepted {len(good):,} and rejected {len(bad):,}. Duplicate rows accounted for {s["duplicates"]} rejections. Failed requests or page errors totaled {s["failed_requests"]}.

- **{s["pass_rate"]:.2%} passed** (accepted rows divided by extracted rows).
- **{s["completeness"]:.2%} complete** (populated cells divided by all 11 fields across extracted rows, including optional cover links).
- Capture ran from {meta["start"]} to {meta["end"]} ({s["capture_seconds"]:.0f} seconds).
- This run took {s["execution_seconds"]} seconds through export. Offline runs exclude collection time.

These checks measure format and consistency. The demo site assigns prices and ratings randomly.

Field | Missing | Invalid
---|---:|---:
"""
    for k in validator.RULES:
        summary += f"{k} | {s['missing'][k]} | {s['invalid'][k]}\n"
    (reports / "validation_summary.md").write_text(summary, encoding="utf8")
    return s


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-pages", type=int, default=config.MAX_PAGES)
    parser.add_argument("--from-raw", action="store_true")
    parser.add_argument("--output", type=Path, default=config.ROOT)
    args = parser.parse_args()
    if args.max_pages is not None and args.max_pages < 1:
        parser.error("Use a positive page limit")
    start = time.monotonic()
    root = args.output.resolve()
    if args.max_pages:
        root = root / "preview"
    stage = root / ".runs" / str(time.time_ns())
    stage.mkdir(parents=True)
    (root / "logs").mkdir(exist_ok=True)
    logging.basicConfig(
        filename=root / "logs/pipeline.log",
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
    )
    print("Working directory", stage)
    if args.from_raw:
        shutil.copytree(root / "data/raw", stage / "data/raw")
    else:
        scraper.crawl(stage, args.max_pages)
    s = build(stage, start)
    print(
        f"{s['scope']} | {s['valid']} accepted | {s['rejected']} rejected | {s['failed_requests']} failures"
    )
    if (
        not s["valid"]
        or s["failed_requests"]
        or (not args.max_pages and s["scope"] != "Full catalogue")
    ):
        raise SystemExit(
            f"Incomplete run retained at {stage}. Published files unchanged."
        )
    for file in stage.rglob("*"):
        if file.is_file():
            target = root / file.relative_to(stage)
            target.parent.mkdir(parents=True, exist_ok=True)
            file.replace(target)
    shutil.rmtree(stage)
    print("Delivered to", root)


if __name__ == "__main__":
    main()
