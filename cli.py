"""
Command-line Shop Bill Reader (no Streamlit).

  python cli.py batch data/dmart/images --mock
  python cli.py single data/dmart/images/dmart-01-good-small.png --mock
  python cli.py eval-dmart
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

try:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
except ImportError:
    pass


def main():
    parser = argparse.ArgumentParser(description="Shop Bill Reader CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_batch = sub.add_parser("batch", help="Process folder → Excel")
    p_batch.add_argument("folder", type=Path)
    p_batch.add_argument("--mock", action="store_true")
    p_batch.add_argument("--out", type=Path, default=ROOT / "output" / "bills.xlsx")

    p_one = sub.add_parser("single", help="Process one image")
    p_one.add_argument("image", type=Path)
    p_one.add_argument("--mock", action="store_true")

    sub.add_parser("eval-dmart", help="Check DMart labels vs manifest")

    sub.add_parser("generate-dmart", help="Regenerate DMart dummy PNGs")

    args = parser.parse_args()

    if args.cmd == "batch":
        cmd = [
            sys.executable,
            str(ROOT / "scripts" / "run_batch.py"),
            str(args.folder),
            "--out",
            str(args.out),
        ]
        if args.mock:
            cmd.append("--mock")
        sys.exit(subprocess.call(cmd))

    if args.cmd == "single":
        sys.path.insert(0, str(ROOT))
        from pipeline import process_path

        bill, status, notes = process_path(args.image, use_mock=args.mock)
        print("status:", status)
        print("notes:", notes)
        print(bill.model_dump_json(indent=2))

    if args.cmd == "eval-dmart":
        sys.exit(subprocess.call([sys.executable, str(ROOT / "scripts" / "eval_dmart_dataset.py")]))

    if args.cmd == "generate-dmart":
        sys.exit(
            subprocess.call([sys.executable, str(ROOT / "scripts" / "generate_dmart_dataset.py"), "--count", "10"])
        )


if __name__ == "__main__":
    main()