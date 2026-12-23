"""Score mock extraction (ground-truth labels) against dataset_manifest.csv."""

from __future__ import annotations

import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from ground_truth import expected_status_for_filename, load_ground_truth
from validation import classify_extraction

MANIFEST = ROOT / "data" / "dmart" / "dataset_manifest.csv"


def main():
    if not MANIFEST.is_file():
        print("Run: python scripts/generate_dmart_dataset.py")
        sys.exit(1)

    rows = list(csv.DictReader(MANIFEST.open(encoding="utf-8")))
    ok = 0
    for row in rows:
        name = row["filename"]
        bill = load_ground_truth(name)
        if bill is None:
            print("SKIP (no label):", name)
            continue
        status, _ = classify_extraction(bill)
        expected = row["expected_status"]
        match = status == expected
        ok += int(match)
        mark = "OK" if match else "FAIL"
        print(f"{mark}  {name}: got={status} expected={expected}")

    print(f"\n{ok}/{len(rows)} manifest rows matched (mock/labels).")
    print("Real photo 00-reference-real.jpg: use vision API and compare total manually.")


if __name__ == "__main__":
    main()