"""
Build a simple HTML report from batch output and open in your browser.
No Streamlit required — stdlib only.

  python scripts/open_report.py
  python scripts/open_report.py output/bills.csv
"""

from __future__ import annotations

import csv
import json
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CSV = ROOT / "output" / "bills.csv"
DEFAULT_JSON = ROOT / "output" / "batch_report.json"
OUT_HTML = ROOT / "output" / "report.html"


def main():
    import sys

    csv_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_CSV
    if not csv_path.is_file():
        print("CSV not found. Run first:")
        print("  python scripts/run_batch.py data/dmart/images --mock --out output/bills.csv")
        sys.exit(1)

    rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
    summary = []
    if DEFAULT_JSON.is_file():
        summary = json.loads(DEFAULT_JSON.read_text(encoding="utf-8"))

    status_colors = {"ok": "#d4edda", "needs_review": "#fff3cd", "refused": "#f8d7da"}
    summary_rows = ""
    for s in summary:
        bg = status_colors.get(s.get("status", ""), "#fff")
        summary_rows += (
            f"<tr style='background:{bg}'>"
            f"<td>{s.get('file','')}</td>"
            f"<td><b>{s.get('status','')}</b></td>"
            f"<td>{s.get('notes') or ''}</td>"
            f"<td>{s.get('total','')}</td>"
            f"<td>{s.get('items_sum','')}</td>"
            f"</tr>"
        )

    table_rows = ""
    for r in rows[:500]:
        table_rows += "<tr>" + "".join(f"<td>{(r.get(h) or '')}</td>" for h in rows[0].keys()) + "</tr>"

    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Shop Bill Reader — Report</title>
<style>
body {{ font-family: Segoe UI, sans-serif; margin: 24px; max-width: 1200px; }}
h1 {{ font-size: 1.4rem; }}
table {{ border-collapse: collapse; width: 100%; margin: 16px 0; font-size: 13px; }}
th, td {{ border: 1px solid #ccc; padding: 6px 8px; text-align: left; }}
th {{ background: #f0f0f0; }}
.note {{ color: #555; font-size: 14px; }}
</style></head><body>
<h1>Shop Bill Reader — batch report</h1>
<p class="note">Source: <code>{csv_path.name}</code> — open this file after each <code>run_batch.py</code> run.</p>
<h2>Per file summary</h2>
<table><tr><th>File</th><th>Status</th><th>Notes</th><th>Total</th><th>Items sum</th></tr>
{summary_rows or '<tr><td colspan="5">No batch_report.json — run run_batch.py</td></tr>'}
</table>
<h2>CSV line items</h2>
<table><tr>{''.join(f'<th>{h}</th>' for h in rows[0].keys())}</tr>{table_rows}</table>
</body></html>"""

    OUT_HTML.parent.mkdir(parents=True, exist_ok=True)
    OUT_HTML.write_text(html, encoding="utf-8")
    url = OUT_HTML.as_uri()
    print("Wrote", OUT_HTML)
    webbrowser.open(url)


if __name__ == "__main__":
    main()