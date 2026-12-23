"""Extract bill JSON from an image using a vision-capable LLM (OpenAI-compatible API)."""

from __future__ import annotations

import base64
import json
import os
from io import BytesIO
from pathlib import Path
from typing import Union

from PIL import Image
from pydantic import ValidationError

from models import BillExtraction, BillItem


class ExtractionError(Exception):
    """The vision model replied, but the reply could not be used."""

EXTRACTION_PROMPT = """You extract retail shop / kirana bills from photos (English, Hindi, or mixed item names).

Rules:
- If the image is NOT a bill/receipt (e.g. selfie, landscape, document), set is_bill=false and refuse_reason.
- If TWO OR MORE separate bills/receipts appear in one photo, set is_bill=true, multiple_bills_detected=true, and extract only the clearest one OR leave items empty with a refuse_reason explaining multiple bills.
- Use null for unreadable fields. Never invent line items or totals.
- qty and price are numbers (rupees). If only a line total is visible, put it in price with qty null.

Return ONLY JSON:
{
  "is_bill": boolean,
  "multiple_bills_detected": boolean,
  "refuse_reason": string or null,
  "shop": string or null,
  "date": string or null,
  "items": [{"name": string, "qty": number or null, "price": number or null}],
  "total": number or null
}"""

MAX_IMAGE_BYTES = 4 * 1024 * 1024
MAX_EDGE_PX = 2048


def prepare_image_bytes(raw: bytes) -> bytes:
    """Resize large images to stay within vision API limits."""
    if len(raw) <= MAX_IMAGE_BYTES:
        try:
            Image.open(BytesIO(raw)).verify()
            return raw
        except Exception:
            pass
    img = Image.open(BytesIO(raw))
    img = img.convert("RGB")
    w, h = img.size
    scale = min(1.0, MAX_EDGE_PX / max(w, h))
    if scale < 1.0:
        img = img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
    buf = BytesIO()
    img.save(buf, format="JPEG", quality=85, optimize=True)
    return buf.getvalue()


def _image_to_data_url(image: Union[str, bytes, Image.Image, Path]) -> str:
    if isinstance(image, (str, Path)):
        raw = prepare_image_bytes(Path(image).read_bytes())
    elif isinstance(image, Image.Image):
        buf = BytesIO()
        image.convert("RGB").save(buf, format="JPEG", quality=85)
        raw = buf.getvalue()
    else:
        raw = prepare_image_bytes(image)
    b64 = base64.standard_b64encode(raw).decode("ascii")
    mime = "image/jpeg"
    return f"data:{mime};base64,{b64}"


def parse_extraction_content(content: str, *, source_filename: str | None = None) -> BillExtraction:
    try:
        data = json.loads(content)
        bill = BillExtraction.model_validate(data)
    except json.JSONDecodeError as exc:
        raise ExtractionError(f"model reply was not valid JSON ({exc.msg})") from exc
    except ValidationError as exc:
        raise ExtractionError(
            f"model reply did not match the bill schema ({exc.error_count()} field error(s))"
        ) from exc
    bill.source_filename = source_filename
    return bill


def extract_bill_from_image(
    image: Union[str, bytes, Image.Image, Path],
    *,
    source_filename: str | None = None,
) -> BillExtraction:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "Set OPENAI_API_KEY for vision extraction, or use --mock / demo mode in the UI."
        )

    from openai import OpenAI

    base_url = os.environ.get("OPENAI_BASE_URL")
    model = os.environ.get("BILL_VISION_MODEL", "gpt-4o-mini")

    client = OpenAI(api_key=api_key, base_url=base_url) if base_url else OpenAI(api_key=api_key)
    data_url = _image_to_data_url(image)

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": EXTRACTION_PROMPT},
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": "Extract this bill. JSON only."},
                    {"type": "image_url", "image_url": {"url": data_url}},
                ],
            },
        ],
        response_format={"type": "json_object"},
        temperature=0,
    )

    content = response.choices[0].message.content or "{}"
    return parse_extraction_content(content, source_filename=source_filename)


def mock_extract_from_filename(name: str) -> BillExtraction:
    """Deterministic scenarios for local testing (matches data/samples/* names)."""
    from ground_truth import load_ground_truth

    labeled = load_ground_truth(Path(name).name)
    if labeled is not None:
        return labeled

    base = Path(name).name.lower()
    if "not-bill" in base or "cat" in base:
        return BillExtraction(
            is_bill=False,
            refuse_reason="Image does not appear to be a shop bill.",
            source_filename=name,
        )
    if "multi" in base or "two-bill" in base:
        return BillExtraction(
            is_bill=True,
            multiple_bills_detected=True,
            refuse_reason="Two receipts visible — upload one at a time.",
            source_filename=name,
        )
    if "wrong-total" in base or "bad-total" in base:
        return BillExtraction(
            shop="Test Store",
            date="2025-03-01",
            items=[
                BillItem(name="Widget", qty=1, price=100),
            ],
            total=999,
            is_bill=True,
            source_filename=name,
        )
    if "hindi" in base:
        return BillExtraction(
            shop="शर्मा किराना",
            date="2025-02-10",
            items=[
                BillItem(name="चावल 1kg", qty=2, price=60),
                BillItem(name="दाल 500g", qty=1, price=85),
            ],
            total=205,
            is_bill=True,
            source_filename=name,
        )
    return BillExtraction(
        shop="Demo Kirana",
        date="2025-01-15",
        items=[
            BillItem(name="Atta 1kg", qty=2, price=55),
            BillItem(name="Oil 1L", qty=1, price=140),
        ],
        total=250,
        is_bill=True,
        source_filename=name,
    )


def mock_extract_for_demo(filename: str = "demo.jpg") -> BillExtraction:
    return mock_extract_from_filename(filename)