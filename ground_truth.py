"""Load labeled ground truth for dataset images (DMart mocks + manual labels)."""

from __future__ import annotations

import json
from pathlib import Path

from models import BillExtraction, BillItem

ROOT = Path(__file__).resolve().parent
DMART_LBL = ROOT / "data" / "dmart" / "labels"


def label_path_for_filename(filename: str) -> Path | None:
    stem = Path(filename).stem
    dmart = DMART_LBL / f"{stem}.json"
    if dmart.is_file():
        return dmart
    generic = ROOT / "data" / "labels" / f"{stem}.json"
    if generic.is_file():
        return generic
    return None


def load_ground_truth(filename: str) -> BillExtraction | None:
    path = label_path_for_filename(filename)
    if not path:
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    items = [BillItem.model_validate(i) for i in data.get("items", [])]
    return BillExtraction(
        shop=data.get("shop"),
        date=data.get("date"),
        items=items,
        total=data.get("total"),
        is_bill=data.get("is_bill", True),
        refuse_reason=data.get("refuse_reason"),
        multiple_bills_detected=data.get("multiple_bills_detected", False),
        source_filename=filename,
    )


def expected_status_for_filename(filename: str) -> str | None:
    path = label_path_for_filename(filename)
    if not path:
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return data.get("expected_status")