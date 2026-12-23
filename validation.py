"""Classify extraction results for Excel and review queues."""

from __future__ import annotations

from models import BillExtraction

Status = str  # ok | needs_review | refused


def classify_extraction(bill: BillExtraction) -> tuple[Status, str]:
    if not bill.is_bill:
        return "refused", bill.refuse_reason or "not a bill"

    if bill.multiple_bills_detected:
        return "needs_review", "multiple bills in one photo — split and re-upload"

    match = bill.total_matches_items()
    if match is False:
        computed = bill.items_sum()
        return "needs_review", f"items sum ({computed}) != total ({bill.total})"
    if match is None:
        if not bill.items and bill.total is None:
            return "needs_review", "no line items and no total extracted"
        return "needs_review", "could not verify total (missing qty/price or total)"
    return "ok", ""