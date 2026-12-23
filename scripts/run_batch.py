"""
Batch-process a folder of bill images → Excel + summary JSON.

Usage:
  python scripts/run_batch.py data/samples --mock
  python scripts/run_batch.py path/to/my/bills --out output/bills.xlsx
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass

from pipeline import process_path

try:
    from excel_export import write_bills_to_excel

    def write_output(path: Path, rows):
        if path.suffix.lower() == ".csv":
            from csv_export import append_bills_to_csv

            if path.is_file():
                path.unlink()
            return append_bills_to_csv(path, rows)
        return write_bills_to_excel(path, rows)
except ImportError:
    from csv_export import append_bills_to_csv

    def write_output(path: Path, rows):
        if path.suffix.lower() != ".csv":
            path = path.with_suffix(".csv")
            print("openpyxl not installed — writing CSV instead:", path)
        if path.is_file():
            path.unlink()
        return append_bills_to_csv(path, rows)

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}


def main():
    parser = argparse.ArgumentParser(description="Batch bill extraction")
    parser.add_argument("input_dir", type=Path, help="Folder of bill images")
    parser.add_argument("--out", type=Path, default=ROOT / "output" / "bills.xlsx")
    parser.add_argument("--mock", action="store_true", help="Use mock extractor (no API)")
    parser.add_argument("--report", type=Path, default=ROOT / "output" / "batch_report.json")
    args = parser.parse_args()

    paths = sorted(p for p in args.input_dir.iterdir() if p.suffix.lower() in IMAGE_EXT)
    if not paths:
        print("No images found in", args.input_dir)
        sys.exit(1)

    rows = []
    report = []
    for p in paths:
        bill, status, notes = process_path(p, use_mock=args.mock)
        rows.append((bill, status, notes))
        report.append(
            {
                "file": p.name,
                "status": status,
                "notes": notes,
                "shop": bill.shop,
                "total": bill.total,
                "items_sum": bill.items_sum(),
            }
        )
        print(f"{p.name}: {status} — {notes or 'ok'}")

    out = write_output(args.out, rows)
    args.out = out
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")

    ok = sum(1 for r in report if r["status"] == "ok")
    print(f"\nSummary: {ok}/{len(report)} ok → {args.out}")


if __name__ == "__main__":
    main()