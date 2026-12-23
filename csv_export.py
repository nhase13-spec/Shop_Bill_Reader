"""CSV export — no openpyxl required (stdlib only)."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable

from models import BillExtraction

HEADERS = [
    "source_file",
    "shop",
    "date",
    "item_name",
    "qty",
    "price",
    "line_total",
    "bill_total",
    "items_sum",
    "status",
    "notes",
]


def _line_total(item) -> float | None:
    if item.qty is not None and item.price is not None:
        return round(item.qty * item.price, 2)
    if item.price is not None:
        return item.price
    return None


def append_bills_to_csv(
    path: Path,
    rows: Iterable[tuple[BillExtraction, str, str]],
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    new_file = not path.is_file()
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if new_file:
            writer.writerow(HEADERS)
        for bill, status, notes in rows:
            src = bill.source_filename or ""
            if not bill.is_bill:
                writer.writerow([src, "", "", "", "", "", "", "", "", status, notes or bill.refuse_reason or ""])
                continue
            items_sum = bill.items_sum()
            if not bill.items:
                writer.writerow(
                    [src, bill.shop or "", bill.date or "", "", "", "", "", bill.total, items_sum, status, notes]
                )
                continue
            for i, item in enumerate(bill.items):
                lt = _line_total(item)
                writer.writerow(
                    [
                        src if i == 0 else "",
                        (bill.shop or "") if i == 0 else "",
                        (bill.date or "") if i == 0 else "",
                        item.name,
                        item.qty,
                        item.price,
                        lt,
                        bill.total if i == 0 else "",
                        items_sum if i == 0 else "",
                        status if i == 0 else "",
                        notes if i == 0 else "",
                    ]
                )
    return path