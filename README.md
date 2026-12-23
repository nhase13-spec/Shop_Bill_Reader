# Shop Bill Reader

Upload kirana / shop bill photos → **Pydantic-validated JSON** → **Excel**, with automatic **total cross-check**.

**New here?** → [GETTING-STARTED.md](GETTING-STARTED.md) (external users, clone, demo vs live API).

Aligned with the CS Hack Reel 11 blueprint: vision LLM, schema checks, `needs_review` queue, and a path to score **X of 50** real bills.

## Architecture

```mermaid
flowchart LR
  subgraph inputs["Inputs"]
    img["Bill images"]
  end

  subgraph entry["Entry points"]
    ui["app.py Streamlit"]
    batch["scripts/run_batch.py"]
    cli["cli.py"]
  end

  subgraph core["Core"]
    pipe["pipeline.py"]
    ext["extractor.py"]
    val["validation.py"]
    mdl["models.py"]
  end

  subgraph modes["Extraction"]
    mock["Mock: ground_truth JSON"]
    api["Live: vision LLM"]
  end

  subgraph outputs["Outputs"]
    csv["CSV / Excel"]
    rpt["batch_report.json"]
    html["report.html"]
  end

  img --> ui
  img --> batch
  img --> cli
  ui --> pipe
  batch --> pipe
  cli --> pipe
  pipe --> ext
  ext --> mock
  ext --> api
  ext --> mdl
  pipe --> val
  val --> mdl
  pipe --> csv
  batch --> rpt
  batch --> html
```

| Step | Module | Role |
|------|--------|------|
| 1 | `extractor.py` | Image → `BillExtraction` (API or mock labels) |
| 2 | `validation.py` | Rules → `ok` / `needs_review` / `refused` |
| 3 | `csv_export.py` / `excel_export.py` | Line items + status to file |

Demo mode uses `data/dmart/labels/*.json` — no API cost. Live mode requires `OPENAI_API_KEY` (or compatible vision endpoint).

## Features

- Multi-image Streamlit uploader + sample fixtures under `data/samples/`
- Status: `ok` | `needs_review` | `refused`
- Excel **append** or replace; includes `source_file` column
- CLI batch runner + JSON report
- Demo/mock mode when `OPENAI_API_KEY` is not set (filename-driven test scenarios)

## Setup

```powershell
cd shop-bill-reader
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
# Edit .env and set OPENAI_API_KEY
```

Generate local test images (no API):

```powershell
python scripts\generate_sample_bills.py
```

## Run the app

```powershell
# Optional: load .env
pip install python-dotenv
python -c "from dotenv import load_dotenv; load_dotenv()"
streamlit run app.py
```

Enable **Demo mode** in the sidebar to try samples without an API key.

## Batch CLI (mock or live)

```powershell
python scripts\run_batch.py data\samples --mock --out output\bills.xlsx
python scripts\run_batch.py D:\path\to\your\bills --out output\bills.xlsx
```

## DMart-style dataset

**Dummy** thermal invoices mimic DMart tax invoices (qty/rate/value, weighted kg, wrong totals). Add your own real bill photos locally (not required for the public repo).

```powershell
python scripts\generate_dmart_dataset.py --count 10
python scripts\run_batch.py data\dmart\images --mock --out output\dmart_bills.xlsx
python scripts\eval_dmart_dataset.py
```

| Path | Contents |
|------|----------|
| `data/dmart/images/` | Dummy `dmart-*.png` receipts |
| `data/dmart/labels/*.json` | Ground truth for mock mode & eval |
| `data/dmart/dataset_manifest.csv` | Expected `ok` / `needs_review` per file |

For **your own** real bills: turn demo off, set `OPENAI_API_KEY`, run batch without `--mock`.

Dummy PNGs are marked `(DUMMY DATA — not a real DMart bill)` on the slip.

## Tests

```powershell
python scripts\generate_sample_bills.py
python scripts\generate_dmart_dataset.py --count 5
pytest tests\ -v
```

`data/eval_manifest.csv` documents expected statuses for the five sample cases (good bill, wrong total, Hindi, not-a-bill, two bills).

## Production checklist (your 50 bills)

1. Collect ~50 bill photos (permission from shop); redact names/phone numbers in copies used for demos.
2. Turn off demo mode; set `BILL_VISION_MODEL` if needed (`gpt-4o`, `gpt-4o-mini`, or compatible).
3. Run batch export; manually count rows with `status=ok` and no missing critical fields.
4. Resume line: *Built a bill-to-Excel reader (vision LLM + schema checks); [X] of [50] bills extracted fully correctly.*

### Blueprint test cases

| Case | Sample file | Expected |
|------|-------------|----------|
| Clean bill | `01-good-bill.png` | ok |
| Wrong total on slip | `02-wrong-total.png` | needs_review |
| Hindi item names | `03-hindi-bill.png` | ok (mock) / verify with API |
| Not a bill | `04-not-bill.png` | refused |
| Two bills in frame | `05-two-bills.png` | needs_review |

Add your own blurry/handwritten photos to `data/my_bills/` and extend `eval_manifest.csv` as you label them.

## Environment

| Variable | Purpose |
|----------|---------|
| `OPENAI_API_KEY` | Vision API key |
| `OPENAI_BASE_URL` | Optional compatible gateway |
| `BILL_VISION_MODEL` | Default `gpt-4o-mini` |