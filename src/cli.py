"""Command-line entry point.

Usage:
    python -m src.cli                       # uses data/ and writes to output/
    python -m src.cli --data path/to/data   # override input directory
    python -m src.cli --out  path/to/out    # override output directory
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .loader import load_bills, load_legislators, load_vote_results, load_votes
from .report import (
    BILL_COLUMNS,
    LEGISLATOR_COLUMNS,
    build_bill_rows,
    build_legislator_rows,
    write_csv,
)

DEFAULT_DATA = Path("data")
DEFAULT_OUT = Path("output")

LEGISLATORS_OUTPUT = "legislators-support-oppose-count.csv"
BILLS_OUTPUT = "bills.csv"


def run(data_dir: Path, out_dir: Path) -> None:
    legislators = load_legislators(data_dir / "legislators.csv")
    bills = load_bills(data_dir / "bills.csv")
    votes = load_votes(data_dir / "votes.csv")
    vote_results = load_vote_results(data_dir / "vote_results.csv")

    write_csv(
        out_dir / LEGISLATORS_OUTPUT,
        LEGISLATOR_COLUMNS,
        build_legislator_rows(legislators, vote_results, votes),
    )
    write_csv(
        out_dir / BILLS_OUTPUT,
        BILL_COLUMNS,
        build_bill_rows(bills, legislators, vote_results, votes),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Quorum legislative reports.")
    parser.add_argument("--data", type=Path, default=DEFAULT_DATA, help="Input CSV directory")
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT, help="Output CSV directory")
    args = parser.parse_args()
    run(args.data, args.out)
    print(f"Wrote reports to {args.out}/")


if __name__ == "__main__":
    main()
