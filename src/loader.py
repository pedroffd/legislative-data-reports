"""CSV ingestion.

One loader function per file. Each one streams rows from a path (or any
iterable of dicts), so the same code paths work for files on disk and for
in-memory data in tests.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Iterable, Iterator

from .models import Bill, Legislator, Vote, VoteResult, VoteType


def _read_rows(source: Path | Iterable[dict]) -> Iterator[dict]:
    if isinstance(source, Path):
        with source.open(newline="", encoding="utf-8") as fh:
            yield from csv.DictReader(fh)
    else:
        yield from source


def load_legislators(source: Path | Iterable[dict]) -> list[Legislator]:
    return [Legislator(id=int(r["id"]), name=r["name"]) for r in _read_rows(source)]


def load_bills(source: Path | Iterable[dict]) -> list[Bill]:
    return [
        Bill(id=int(r["id"]), title=r["title"], sponsor_id=int(r["sponsor_id"]))
        for r in _read_rows(source)
    ]


def load_votes(source: Path | Iterable[dict]) -> list[Vote]:
    return [Vote(id=int(r["id"]), bill_id=int(r["bill_id"])) for r in _read_rows(source)]


def load_vote_results(source: Path | Iterable[dict]) -> list[VoteResult]:
    return [
        VoteResult(
            id=int(r["id"]),
            legislator_id=int(r["legislator_id"]),
            vote_id=int(r["vote_id"]),
            vote_type=VoteType(int(r["vote_type"])),
        )
        for r in _read_rows(source)
    ]
