"""Single entry: image bytes → extraction → status."""

from __future__ import annotations

import os
from pathlib import Path

from extractor import ExtractionError, extract_bill_from_image, mock_extract_from_filename
from models import BillExtraction
from validation import classify_extraction


def process_image(
    raw: bytes,
    *,
    filename: str = "upload.jpg",
    use_mock: bool | None = None,
) -> tuple[BillExtraction, str, str]:
    if use_mock is None:
        use_mock = not bool(os.environ.get("OPENAI_API_KEY"))

    if use_mock:
        bill = mock_extract_from_filename(filename)
    else:
        try:
            bill = extract_bill_from_image(raw, source_filename=filename)
        except ExtractionError as exc:
            return (
                BillExtraction(source_filename=filename),
                "needs_review",
                f"extraction failed: {exc}",
            )

    status, notes = classify_extraction(bill)
    return bill, status, notes


def process_path(path: Path, *, use_mock: bool | None = None) -> tuple[BillExtraction, str, str]:
    return process_image(path.read_bytes(), filename=path.name, use_mock=use_mock)