"""Streamlit UI: upload bill photos → validate totals → export Excel."""

from __future__ import annotations

import os
from pathlib import Path

import streamlit as st

try:
    from dotenv import load_dotenv

    load_dotenv(Path(__file__).resolve().parent / ".env")
except ImportError:
    pass

from excel_export import append_bills_to_excel, write_bills_to_excel
from pipeline import process_image

st.set_page_config(page_title="Shop Bill Reader", layout="wide")

st.title("Shop Bill Reader")
st.caption(
    "Upload shop bill photos → structured rows → Excel. "
    "Rows are flagged **needs_review** when sum(line items) ≠ total."
)

has_key = bool(os.environ.get("OPENAI_API_KEY"))
use_mock = st.sidebar.checkbox(
    "Demo mode (mock extraction, no API)",
    value=not has_key,
    help="Uses filename-based fixtures in data/samples when unchecked API is missing.",
)
if not has_key and not use_mock:
    st.sidebar.warning("Set `OPENAI_API_KEY` or enable demo mode.")

out_path = Path(st.sidebar.text_input("Excel file", value="output/bills.xlsx"))
replace_file = st.sidebar.checkbox("Replace Excel on export (else append)", value=False)

uploaded = st.file_uploader(
    "Bill images",
    type=["png", "jpg", "jpeg", "webp"],
    accept_multiple_files=True,
)

dmart_dir = Path("data/dmart/images")
dmart_names: list[str] = []
if dmart_dir.is_dir():
    dmart_names = sorted(
        {p.name for p in dmart_dir.glob("*.png")} | {p.name for p in dmart_dir.glob("*.jpg")}
    )
if dmart_names:
    pick_d = st.sidebar.multiselect("DMart dataset (dummy)", dmart_names, key="dmart_pick")
    if pick_d and st.sidebar.button("Process DMart samples"):
        st.session_state.results = []
        for name in pick_d:
            raw = (dmart_dir / name).read_bytes()
            bill, status, notes = process_image(raw, filename=name, use_mock=use_mock)
            st.session_state.results.append(
                {"filename": name, "bill": bill, "status": status, "notes": notes}
            )

samples_dir = Path("data/samples")
if samples_dir.is_dir():
    sample_names = sorted(p.name for p in samples_dir.glob("*.png"))
    if sample_names:
        pick = st.sidebar.multiselect("Load sample images", sample_names)
        if pick and st.sidebar.button("Process samples"):
            st.session_state.results = []
            for name in pick:
                fpath = samples_dir / name
                bill, status, notes = process_image(
                    fpath.read_bytes(), filename=name, use_mock=use_mock
                )
                st.session_state.results.append(
                    {"filename": name, "bill": bill, "status": status, "notes": notes}
                )

if "results" not in st.session_state:
    st.session_state.results = []

if uploaded and st.button("Extract all", type="primary"):
    st.session_state.results = []
    for f in uploaded:
        bill, status, notes = process_image(f.read(), filename=f.name, use_mock=use_mock)
        st.session_state.results.append(
            {"filename": f.name, "bill": bill, "status": status, "notes": notes}
        )

if st.session_state.results:
    ok = sum(1 for r in st.session_state.results if r["status"] == "ok")
    review = sum(1 for r in st.session_state.results if r["status"] == "needs_review")
    refused = sum(1 for r in st.session_state.results if r["status"] == "refused")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Processed", len(st.session_state.results))
    c2.metric("OK", ok)
    c3.metric("Needs review", review)
    c4.metric("Refused", refused)

    for row in st.session_state.results:
        with st.expander(f"{row['filename']} — {row['status']}", expanded=False):
            if row["notes"]:
                st.caption(row["notes"])
            st.json(row["bill"].model_dump())
            col_a, col_b = st.columns(2)
            with col_a:
                for base in (dmart_dir, samples_dir):
                    img_path = base / row["filename"]
                    if img_path.is_file():
                        st.image(str(img_path), use_container_width=True)
                        break

    export_rows = [(r["bill"], r["status"], r["notes"]) for r in st.session_state.results]
    if st.button("Export to Excel"):
        if replace_file:
            write_bills_to_excel(out_path, export_rows)
        else:
            append_bills_to_excel(out_path, export_rows)
        st.success(f"Saved {len(export_rows)} bill(s) → {out_path.resolve()}")

    if out_path.is_file():
        st.download_button(
            "Download Excel",
            data=out_path.read_bytes(),
            file_name=out_path.name,
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )

with st.expander("How validation works"):
    st.markdown(
        """
        - **ok** — `is_bill` and computed sum of line items matches printed total (±₹0.02).
        - **needs_review** — total mismatch, missing fields, or multiple bills in one photo.
        - **refused** — not a bill (e.g. random photo).

        For production: collect ~50 real bills (redact names/phones), run batch mode, and track
        `[X] of 50` fully correct extractions for your resume.
        """
    )