import csv
from pathlib import Path

from extractor import mock_extract_from_filename
from ground_truth import load_ground_truth
from validation import classify_extraction

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "dmart" / "dataset_manifest.csv"


def test_dmart_manifest_exists():
    assert MANIFEST.is_file(), "run scripts/generate_dmart_dataset.py"


def test_dmart_labels_match_manifest():
    rows = list(csv.DictReader(MANIFEST.open(encoding="utf-8")))
    assert len(rows) >= 5
    for row in rows:
        if row["filename"].startswith("dmart-"):
            bill = mock_extract_from_filename(row["filename"])
            status, _ = classify_extraction(bill)
            assert status == row["expected_status"], row["filename"]


def test_weighted_qty_sums():
    bill = load_ground_truth("dmart-02-good-weighted.png")
    assert bill is not None
    assert bill.total_matches_items() is True