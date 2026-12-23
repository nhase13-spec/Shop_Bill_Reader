import csv
from pathlib import Path

from extractor import mock_extract_from_filename
from models import BillExtraction, BillItem
from pipeline import process_image
from validation import classify_extraction

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "eval_manifest.csv"
SAMPLES = ROOT / "data" / "samples"


def test_total_matches():
    bill = BillExtraction(
        items=[BillItem(name="a", qty=2, price=10), BillItem(name="b", qty=1, price=5)],
        total=25,
    )
    assert bill.items_sum() == 25
    assert bill.total_matches_items() is True


def test_total_mismatch_flags_review():
    bill = BillExtraction(items=[BillItem(name="a", qty=1, price=10)], total=99)
    status, notes = classify_extraction(bill)
    assert status == "needs_review"
    assert "!=" in notes


def test_mock_fixtures_match_manifest():
    if not MANIFEST.is_file():
        return
    with MANIFEST.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        bill = mock_extract_from_filename(row["filename"])
        status, _ = classify_extraction(bill)
        assert status == row["expected_status"], row["filename"]


def test_pipeline_mock_bytes():
    bill, status, _ = process_image(b"fake", filename="04-not-bill.png", use_mock=True)
    assert not bill.is_bill
    assert status == "refused"