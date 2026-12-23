"""
Generate dummy DMart-style tax invoice images + ground-truth JSON.

Usage:
  python scripts/generate_dmart_dataset.py
  python scripts/generate_dmart_dataset.py --count 15
"""

from __future__ import annotations

import argparse
import json
import random
import shutil
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
IMG_DIR = ROOT / "data" / "dmart" / "images"
LBL_DIR = ROOT / "data" / "dmart" / "labels"
MANIFEST = ROOT / "data" / "dmart" / "dataset_manifest.csv"

BRANCHES = [
    "DMART HENJAMADI",
    "DMART WAKAD",
    "DMART KOTHRUD",
    "DMART VIMAN NAGAR",
]
GSTIN = "27AACCA8432H1ZQ"  # fictional dummy GSTIN


@dataclass
class LineItem:
    name: str
    qty: float
    rate: float

    @property
    def value(self) -> float:
        return round(self.qty * self.rate, 2)


@dataclass
class DmartBillSpec:
    file_id: str
    branch: str
    date: str
    bill_no: str
    items: list[LineItem]
    printed_total: float | None  # None → use computed
    expected_status: str
    notes: str

    def computed_total(self) -> float:
        return round(sum(i.value for i in self.items), 2)

    def total_on_slip(self) -> float:
        if self.printed_total is not None:
            return self.printed_total
        return self.computed_total()

    def to_ground_truth(self) -> dict:
        total = self.total_on_slip()
        return {
            "is_bill": True,
            "multiple_bills_detected": False,
            "refuse_reason": None,
            "shop": f"DMart ({self.branch})",
            "date": self.date,
            "items": [
                {"name": i.name, "qty": i.qty, "price": i.rate}
                for i in self.items
            ],
            "total": total,
            "source_filename": f"{self.file_id}.png",
            "expected_status": self.expected_status,
            "items_sum": self.computed_total(),
        }


def _font(size: int, mono: bool = True):
    names = ["consola.ttf", "cour.ttf", "Courier New.ttf", "arial.ttf"] if mono else ["arial.ttf"]
    for name in names:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def render_dmart_invoice(spec: DmartBillSpec, path: Path) -> None:
    f_sm = _font(11)
    f_md = _font(13)
    f_lg = _font(15)

    line_h = 14
    header_lines = 12
    body_lines = len(spec.items) + 6
    h = 40 + (header_lines + body_lines) * line_h + 60
    w = 400
    img = Image.new("L", (w, h), 255)
    draw = ImageDraw.Draw(img)

    y = 8

    def center(text: str, font, dy: int = 16):
        nonlocal y
        tw = draw.textlength(text, font=font)
        draw.text(((w - tw) / 2, y), text, fill=0, font=font)
        y += dy

    center("D-Mart", f_lg, 18)
    center("AVENUE SUPERMARTS LTD", f_sm, 14)
    center(spec.branch, f_sm, 14)
    draw.text((10, y), f"GSTIN : {GSTIN}", fill=0, font=f_sm)
    y += line_h
    center("TAX INVOICE", f_md, 18)
    draw.text((10, y), f"Date: {spec.date}    Bill: {spec.bill_no}", fill=0, font=f_sm)
    y += line_h + 4
    draw.line((8, y, w - 8, y), fill=0)
    y += 6
    draw.text((10, y), "Item", fill=0, font=f_sm)
    draw.text((200, y), "Qty", fill=0, font=f_sm)
    draw.text((250, y), "Rate", fill=0, font=f_sm)
    draw.text((330, y), "Value", fill=0, font=f_sm)
    y += line_h
    draw.line((8, y, w - 8, y), fill=0)
    y += 4

    for item in spec.items:
        name = item.name[:28]
        draw.text((10, y), name, fill=0, font=f_sm)
        draw.text((200, y), f"{item.qty:g}", fill=0, font=f_sm)
        draw.text((248, y), f"{item.rate:.2f}", fill=0, font=f_sm)
        draw.text((320, y), f"{item.value:.2f}", fill=0, font=f_sm)
        y += line_h

    y += 4
    draw.line((8, y, w - 8, y), fill=0)
    y += 8
    total = spec.total_on_slip()
    draw.text((10, y), f"ITEMS: {len(spec.items)}", fill=0, font=f_sm)
    y += line_h
    draw.text((10, y), f"TOTAL AMOUNT (Rs) {total:.2f}", fill=0, font=f_md)
    y += line_h + 4
    draw.text((10, y), "UPI SALE COMPLETE", fill=0, font=f_sm)
    y += line_h
    draw.text((10, y), "This is a Computer generated Invoice", fill=0, font=f_sm)
    y += line_h
    draw.text((10, y), "(DUMMY DATA — not a real DMart bill)", fill=0, font=f_sm)

    path.parent.mkdir(parents=True, exist_ok=True)
    img.convert("RGB").save(path)


def build_specs(extra_count: int) -> list[DmartBillSpec]:
    specs: list[DmartBillSpec] = [
        DmartBillSpec(
            file_id="dmart-01-good-small",
            branch=BRANCHES[0],
            date="20/11/2025",
            bill_no="414310315-000101",
            items=[
                LineItem("GOKUL FULL CR 500g", 1, 41.00),
                LineItem("NUTRILITE POHA 700g", 1, 49.00),
                LineItem("HALDIRAM ALU 250g", 1, 34.00),
            ],
            printed_total=None,
            expected_status="ok",
            notes="small grocery basket",
        ),
        DmartBillSpec(
            file_id="dmart-02-good-weighted",
            branch=BRANCHES[1],
            date="21/11/2025",
            bill_no="414310315-000102",
            items=[
                LineItem("LONSON WHEAT", 0.884, 44.50),
                LineItem("SUGAR", 1.950, 30.00),
                LineItem("GHEE", 1.0, 88.77),
            ],
            printed_total=None,
            expected_status="ok",
            notes="decimal kg qty like real DMart",
        ),
        DmartBillSpec(
            file_id="dmart-03-wrong-total",
            branch=BRANCHES[2],
            date="22/11/2025",
            bill_no="414310315-000103",
            items=[
                LineItem("BROOKE BOND TAJ", 1, 125.50),
                LineItem("DHARA GROUNDNUT 1L", 1, 215.00),
                LineItem("ACT II BUTTER 450g", 1, 99.02),
            ],
            printed_total=999.99,
            expected_status="needs_review",
            notes="printed total wrong vs line items",
        ),
        DmartBillSpec(
            file_id="dmart-04-medium-basket",
            branch=BRANCHES[3],
            date="23/11/2025",
            bill_no="414310315-000104",
            items=[
                LineItem("BASMATI RICE 1kg", 1, 48.50),
                LineItem("TOOR DAL 1kg", 1, 93.00),
                LineItem("SURF EXCEL 1kg", 1, 125.50),
                LineItem("COLGATE 200g", 1, 69.30),
                LineItem("TATA TEA 500g", 1, 215.00),
                LineItem("BRITANNIA BREAD", 1, 42.00),
            ],
            printed_total=None,
            expected_status="ok",
            notes="medium 6-item basket",
        ),
        DmartBillSpec(
            file_id="dmart-05-savings-mrp",
            branch=BRANCHES[0],
            date="24/11/2025",
            bill_no="414310315-000105",
            items=[
                LineItem("LADIES CLOTH FO-FO5", 1, 299.00),
                LineItem("SNICKERS MULTIPACK", 1, 119.00),
                LineItem("PAMPERS SMALL", 1, 234.50),
            ],
            printed_total=None,
            expected_status="ok",
            notes="mixed FMCG + non-food style lines",
        ),
    ]

    rng = random.Random(42)
    catalog = [
        ("PARLE G 800g", 1, 62.0),
        ("MTR RTE PAV BHAJI", 1, 55.0),
        ("KELLOGGS CHOCOS", 1, 185.0),
        ("VIM BAR 3x150g", 1, 48.0),
        ("EVEREST GARAM MASALA", 1, 38.0),
        ("AMUL TAAZA 1L", 2, 27.0),
        ("ONION 1kg", 1.2, 32.0),
        ("POTATO 1kg", 2.0, 28.0),
    ]

    for i in range(extra_count):
        n = rng.randint(3, 8)
        picks = [catalog[j] for j in rng.sample(range(len(catalog)), k=n)]
        items = [LineItem(name, qty, rate) for name, qty, rate in picks]
        wrong = i % 7 == 6
        spec = DmartBillSpec(
            file_id=f"dmart-auto-{i + 6:02d}",
            branch=rng.choice(BRANCHES),
            date=f"{10 + (i % 18):02d}/11/2025",
            bill_no=f"414310315-{100200 + i}",
            items=items,
            printed_total=7777.77 if wrong else None,
            expected_status="needs_review" if wrong else "ok",
            notes="auto-generated variant" + (" wrong total" if wrong else ""),
        )
        specs.append(spec)

    return specs


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--count", type=int, default=10, help="Extra random bills beyond the 5 fixed")
    args = parser.parse_args()

    IMG_DIR.mkdir(parents=True, exist_ok=True)
    LBL_DIR.mkdir(parents=True, exist_ok=True)

    specs = build_specs(args.count)
    rows = ["filename,expected_status,expected_total,items_sum,notes"]

    for spec in specs:
        png = IMG_DIR / f"{spec.file_id}.png"
        render_dmart_invoice(spec, png)
        truth = spec.to_ground_truth()
        (LBL_DIR / f"{spec.file_id}.json").write_text(
            json.dumps(truth, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        rows.append(
            f"{spec.file_id}.png,{spec.expected_status},{truth['total']},{truth['items_sum']},{spec.notes}"
        )

    MANIFEST.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"Wrote {len(specs)} bills → {IMG_DIR}")
    print(f"Labels → {LBL_DIR}")
    print(f"Manifest → {MANIFEST}")


if __name__ == "__main__":
    main()