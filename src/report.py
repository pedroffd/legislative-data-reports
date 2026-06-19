"""Aggregation + CSV emission.

Two reports:
  * legislators -> (supported, opposed) counts
  * bills       -> (supporter, opposer, primary sponsor name) counts

`build_*_rows` returns plain dicts so the writer stays decoupled from the
aggregation logic, which makes it easy to swap the CSV writer for JSON, an
HTTP response, or a list-driven input later.
"""

from __future__ import annotations

import csv
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from .models import Bill, Legislator, Vote, VoteResult, VoteType

UNKNOWN_SPONSOR = "Unknown"

LEGISLATOR_COLUMNS = ["id", "name", "num_supported_bills", "num_opposed_bills"]
BILL_COLUMNS = ["id", "title", "supporter_count", "opposer_count", "primary_sponsor"]


@dataclass
class Tally:
    supported: int = 0
    opposed: int = 0

    def record(self, vote_type: VoteType) -> None:
        if vote_type is VoteType.YEA:
            self.supported += 1
        elif vote_type is VoteType.NAY:
            self.opposed += 1


def _tally_votes(
    vote_results: Iterable[VoteResult],
    votes: Iterable[Vote],
) -> tuple[dict[int, Tally], dict[int, Tally]]:
    """Single pass over vote results, bucketed by legislator and by bill."""
    vote_to_bill = {v.id: v.bill_id for v in votes}
    by_legislator: dict[int, Tally] = defaultdict(Tally)
    by_bill: dict[int, Tally] = defaultdict(Tally)

    for vr in vote_results:
        by_legislator[vr.legislator_id].record(vr.vote_type)
        bill_id = vote_to_bill.get(vr.vote_id)
        if bill_id is not None:
            by_bill[bill_id].record(vr.vote_type)

    return by_legislator, by_bill


def build_legislator_rows(
    legislators: Iterable[Legislator],
    vote_results: Iterable[VoteResult],
    votes: Iterable[Vote],
) -> list[dict]:
    by_legislator, _ = _tally_votes(vote_results, votes)
    return [
        {
            "id": leg.id,
            "name": leg.name,
            "num_supported_bills": by_legislator[leg.id].supported,
            "num_opposed_bills": by_legislator[leg.id].opposed,
        }
        for leg in legislators
    ]


def build_bill_rows(
    bills: Iterable[Bill],
    legislators: Iterable[Legislator],
    vote_results: Iterable[VoteResult],
    votes: Iterable[Vote],
) -> list[dict]:
    legislator_names = {leg.id: leg.name for leg in legislators}
    _, by_bill = _tally_votes(vote_results, votes)
    return [
        {
            "id": bill.id,
            "title": bill.title,
            "supporter_count": by_bill[bill.id].supported,
            "opposer_count": by_bill[bill.id].opposed,
            "primary_sponsor": legislator_names.get(bill.sponsor_id, UNKNOWN_SPONSOR),
        }
        for bill in bills
    ]


def write_csv(path: Path, columns: list[str], rows: Iterable[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
