from __future__ import annotations

from pathlib import Path
from typing import Iterable

from openpyxl import Workbook, load_workbook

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


def _open_or_create(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        wb = load_workbook(path)
        ws = wb["Bills"] if "Bills" in wb.sheetnames else wb.active
        if ws.max_row == 1 and ws.cell(1, 1).value is None:
            ws.append(HEADERS)
        elif ws.cell(1, 1).value != "source_file":
            ws.insert_rows(1)
            ws.delete_rows(2)
            for col, h in enumerate(HEADERS, start=1):
                ws.cell(1, col, h)
        return wb, ws
    wb = Workbook()
    ws = wb.active
    ws.title = "Bills"
    ws.append(HEADERS)
    return wb, ws


def _write_bill_rows(ws, bill: BillExtraction, status: str, notes: str) -> None:
    src = bill.source_filename or ""
    if not bill.is_bill:
        ws.append(
            [
                src,
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                "",
                status,
                notes or bill.refuse_reason or "not a bill",
            ]
        )
        return

    items_sum = bill.items_sum()
    if not bill.items:
        ws.append(
            [
                src,
                bill.shop or "",
                bill.date or "",
                "",
                "",
                "",
                "",
                bill.total,
                items_sum,
                status,
                notes,
            ]
        )
        return

    for i, item in enumerate(bill.items):
        line = None
        if item.qty is not None and item.price is not None:
            line = round(item.qty * item.price, 2)
        elif item.price is not None:
            line = item.price
        ws.append(
            [
                src if i == 0 else "",
                bill.shop or "" if i == 0 else "",
                bill.date or "" if i == 0 else "",
                item.name,
                item.qty,
                item.price,
                line,
                bill.total if i == 0 else "",
                items_sum if i == 0 else "",
                status if i == 0 else "",
                notes if i == 0 else "",
            ]
        )


def append_bills_to_excel(
    path: Path,
    rows: Iterable[tuple[BillExtraction, str, str]],
) -> Path:
    """Each row is (extraction, status, notes). Appends to existing workbook."""
    wb, ws = _open_or_create(path)
    for bill, status, notes in rows:
        _write_bill_rows(ws, bill, status, notes)
    wb.save(path)
    return path


def write_bills_to_excel(
    path: Path,
    rows: Iterable[tuple[BillExtraction, str, str]],
) -> Path:
    """Overwrite workbook with the given rows."""
    if path.is_file():
        path.unlink()
    return append_bills_to_excel(path, rows)