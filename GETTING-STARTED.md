# Getting started (external users)

Anyone can run **Shop Bill Reader** on Windows, macOS, or Linux. You only need **Python 3.11+** and (for the web UI or AI) internet to install packages.

## What you get

- **Demo mode** — processes dummy DMart/sample bills using built-in labels (no OpenAI, no cost).
- **Live mode** — reads real bill photos with a vision API (`OPENAI_API_KEY` or compatible).
- **Outputs** — `output/bills.csv` or `.xlsx` plus `batch_report.json`.

## 1. Get the code

Copy or clone the `shop-bill-reader` folder (or the whole `AI Projects` repo if shared that way).

```text
shop-bill-reader/
  app.py              # Streamlit UI (optional)
  cli.py              # CLI without browser
  scripts/            # batch + dataset generators
  data/dmart/images/  # sample + dummy bills (reference JPG may or may not be included)
```

> **Privacy:** If the maintainer did not ship `00-reference-real.jpg`, add your own bill images under `data/my_bills/`.

## 2. Install Python

- Download Python 3.11+ from [python.org](https://www.python.org/downloads/).
- During install on Windows, check **“Add python to PATH”**.

Verify:

```bash
python --version
# or on Windows:
py -3.12 --version
```

## 3. Virtual environment (recommended)

**Windows (PowerShell):**

```powershell
cd path\to\shop-bill-reader
python -m venv .venv
.\.venv\Scripts\activate
```

**macOS / Linux:**

```bash
cd path/to/shop-bill-reader
python3 -m venv .venv
source .venv/bin/activate
```

## 4. Install dependencies

**Full install (UI + Excel + AI):**

```bash
pip install -r requirements.txt
```

**Minimal install (CLI + demo only, smaller download):**

```bash
pip install -r requirements-minimal.txt
```

If `pip` fails (corporate firewall), see [INSTALL-NETWORK.md](INSTALL-NETWORK.md).

## 5. Run without paying for AI (demo)

Generate dummy DMart receipts (if not already present):

```bash
python scripts/generate_dmart_dataset.py --count 10
python scripts/generate_sample_bills.py
```

**Option A — CLI (no Streamlit):**

```bash
python scripts/run_batch.py data/dmart/images --mock --out output/bills.csv
python scripts/eval_dmart_dataset.py
python cli.py single data/dmart/images/dmart-01-good-small.png --mock
```

Open `output/bills.csv` in Excel or Google Sheets.

**Option B — Web UI (needs `pip install streamlit`):**

```bash
streamlit run app.py
```

In the browser: enable **Demo mode** → select **DMart dataset** → **Process** → **Export to Excel**.

**Option C — HTML report (no Streamlit, stdlib only):**

After `run_batch.py`:

```bash
python scripts/open_report.py
```

Opens `output/report.html` in your default browser.

## 6. Run with real bill photos (live / vision API)

1. Copy `.env.example` to `.env` and set:

   ```env
   OPENAI_API_KEY=your-key-here
   # Optional:
   # OPENAI_BASE_URL=https://your-gateway/v1
   # BILL_VISION_MODEL=gpt-4o-mini
   ```

2. Turn **off** demo mode in the app, or omit `--mock` in the CLI:

   ```bash
   python scripts/run_batch.py path/to/your/photos --out output/bills.xlsx
   ```

3. Check rows with `status=needs_review` (total mismatch, multiple bills in one image, etc.).

Works with any **OpenAI-compatible** vision endpoint; exact model name depends on your provider.

## 7. Verify install

```bash
pytest tests/ -v
```

Expect **7 passed** after generating the DMart dataset.

## 8. GitHub Action (optional)

This folder is an app, not a hosted service. To share with teammates:

- Push to a GitHub repo.
- They clone, follow steps 2–5.
- For CI-style eval, copy patterns from the sibling project `ai-examiner`.

## Quick reference

| I want to… | Command |
|------------|---------|
| Try demo, no API | `python scripts/run_batch.py data/dmart/images --mock --out output/bills.csv` |
| Web UI | `streamlit run app.py` (demo mode on) |
| Real photos | Set `OPENAI_API_KEY`, run without `--mock` |
| Regenerate fake DMart bills | `python scripts/generate_dmart_dataset.py --count 15` |
| Fix pip / network errors | [INSTALL-NETWORK.md](INSTALL-NETWORK.md) |

## Support

This is a learning/portfolio project (CS Hack Reel 11 blueprint). No official vendor support. Open issues in the repo you received it from, or extend the code locally.