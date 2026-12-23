"""Generate PNG receipt fixtures for offline testing (no API)."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "samples"


def _font(size: int = 18):
    try:
        return ImageFont.truetype("arial.ttf", size)
    except OSError:
        return ImageFont.load_default()


def draw_receipt(title: str, lines: list[str], total: str, path: Path) -> None:
    w, h = 420, 80 + 28 * (len(lines) + 4)
    img = Image.new("RGB", (w, h), "white")
    draw = ImageDraw.Draw(img)
    f = _font()
    y = 16
    draw.text((20, y), title, fill="black", font=f)
    y += 32
    for line in lines:
        draw.text((20, y), line, fill="black", font=f)
        y += 26
    draw.line((20, y, w - 20, y), fill="gray")
    y += 12
    draw.text((20, y), f"TOTAL: {total}", fill="black", font=f)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)


def main():
    draw_receipt(
        "DEMO KIRANA",
        ["Atta 1kg  x2  @55", "Oil 1L    x1  @140"],
        "250",
        OUT / "01-good-bill.png",
    )
    draw_receipt(
        "TEST STORE",
        ["Widget x1 @100"],
        "999",
        OUT / "02-wrong-total.png",
    )
    draw_receipt(
        "शर्मा किराना",
        ["चावल 1kg x2 @60", "दाल 500g x1 @85"],
        "205",
        OUT / "03-hindi-bill.png",
    )
    img = Image.new("RGB", (400, 300), (120, 180, 220))
    ImageDraw.Draw(img).text((40, 120), "Not a bill — beach photo", fill="white", font=_font(22))
    img.save(OUT / "04-not-bill.png")

    wide = Image.new("RGB", (700, 320), "white")
    d = ImageDraw.Draw(wide)
    d.rectangle((20, 40, 320, 280), outline="black")
    d.text((40, 60), "Bill A TOTAL 100", fill="black", font=_font())
    d.rectangle((360, 40, 660, 280), outline="black")
    d.text((380, 60), "Bill B TOTAL 200", fill="black", font=_font())
    d.text((20, 8), "Two bills in one photo", fill="red", font=_font(16))
    wide.save(OUT / "05-two-bills.png")

    print("Wrote samples to", OUT)


if __name__ == "__main__":
    main()