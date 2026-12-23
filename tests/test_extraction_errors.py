from unittest.mock import MagicMock, patch

import pytest

from extractor import ExtractionError, parse_extraction_content
from models import BillExtraction
from pipeline import process_image


def test_parse_invalid_json_raises_extraction_error():
    with pytest.raises(ExtractionError, match="not valid JSON"):
        parse_extraction_content("not json at all", source_filename="x.jpg")


def test_parse_invalid_schema_raises_extraction_error():
    with pytest.raises(ExtractionError, match="did not match the bill schema"):
        parse_extraction_content('{"items": "not-a-list", "is_bill": true}', source_filename="x.jpg")


def test_pipeline_returns_needs_review_on_extraction_error():
    with patch("pipeline.extract_bill_from_image", side_effect=ExtractionError("bad schema")):
        bill, status, notes = process_image(b"bytes", filename="broken.jpg", use_mock=False)

    assert status == "needs_review"
    assert "extraction failed" in notes
    assert bill.source_filename == "broken.jpg"


def test_parse_valid_content():
    bill = parse_extraction_content(
        '{"is_bill": true, "items": [{"name": "Tea", "qty": 1, "price": 10}], "total": 10}',
        source_filename="ok.jpg",
    )
    assert bill.shop is None
    assert bill.total == 10
    assert bill.source_filename == "ok.jpg"


def test_batch_continues_after_extraction_error(tmp_path):
    img_ok = tmp_path / "good.png"
    img_ok.write_bytes(b"\x89PNG\r\n\x1a\n")  # minimal; mock uses filename not bytes
    img_bad = tmp_path / "bad.png"
    img_bad.write_bytes(b"\x89PNG\r\n\x1a\n")

    calls = {"n": 0}

    def fake_extract(raw, source_filename=None):
        calls["n"] += 1
        if source_filename == "bad.png":
            raise ExtractionError("simulated bad reply")
        return BillExtraction(
            shop="S",
            items=[],
            total=None,
            is_bill=True,
            source_filename=source_filename,
        )

    with patch("pipeline.extract_bill_from_image", side_effect=fake_extract):
        from pipeline import process_path

        _, s1, _ = process_path(img_ok, use_mock=False)
        _, s2, n2 = process_path(img_bad, use_mock=False)

    assert calls["n"] == 2
    assert s2 == "needs_review"
    assert "extraction failed" in n2