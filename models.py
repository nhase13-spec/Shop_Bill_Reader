from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, Field, field_validator


class BillItem(BaseModel):
    name: str
    qty: Optional[float] = None
    price: Optional[float] = None


class BillExtraction(BaseModel):
    shop: Optional[str] = None
    date: Optional[str] = None
    items: list[BillItem] = Field(default_factory=list)
    total: Optional[float] = None
    is_bill: bool = True
    refuse_reason: Optional[str] = None
    multiple_bills_detected: bool = False
    source_filename: Optional[str] = None

    @field_validator("items", mode="before")
    @classmethod
    def coerce_items(cls, v):
        if v is None:
            return []
        return v

    def items_sum(self) -> Optional[float]:
        prices = []
        for item in self.items:
            if item.qty is not None and item.price is not None:
                prices.append(item.qty * item.price)
            elif item.price is not None:
                prices.append(item.price)
        if not prices:
            return None
        return round(sum(prices), 2)

    def total_matches_items(self, tolerance: float = 0.02) -> Optional[bool]:
        if self.total is None:
            return None
        computed = self.items_sum()
        if computed is None:
            return None
        return abs(computed - self.total) <= tolerance