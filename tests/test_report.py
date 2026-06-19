"""Unit tests for the aggregation layer.

Built around a tiny synthetic dataset so the expected numbers can be
verified by hand. Covers:

* yea/nay counts per legislator
* yea/nay counts per bill
* sponsor name resolution + "Unknown" fallback
* legislators with no votes still appear with zeros
* bills with no associated vote still appear with zeros
"""

from __future__ import annotations

import csv
from pathlib import Path

from src.loader import (
    load_bills,
    load_legislators,
    load_vote_results,
    load_votes,
)
from src.report import (
    BILL_COLUMNS,
    LEGISLATOR_COLUMNS,
    UNKNOWN_SPONSOR,
    build_bill_rows,
    build_legislator_rows,
    write_csv,
)


LEGISLATORS = [
    {"id": "1", "name": "Alice"},
    {"id": "2", "name": "Bob"},
    {"id": "3", "name": "Carol"},
    {"id": "4", "name": "Silent"},  # never votes
]

BILLS = [
    {"id": "100", "title": "Bill A", "sponsor_id": "1"},
    {"id": "200", "title": "Bill B", "sponsor_id": "999"},  # missing sponsor
    {"id": "300", "title": "Bill C (no vote)", "sponsor_id": "2"},
]

VOTES = [
    {"id": "10", "bill_id": "100"},
    {"id": "20", "bill_id": "200"},
]

VOTE_RESULTS = [
    {"id": "1", "legislator_id": "1", "vote_id": "10", "vote_type": "1"},  # Alice yea on A
    {"id": "2", "legislator_id": "2", "vote_id": "10", "vote_type": "2"},  # Bob nay on A
    {"id": "3", "legislator_id": "3", "vote_id": "10", "vote_type": "1"},  # Carol yea on A
    {"id": "4", "legislator_id": "1", "vote_id": "20", "vote_type": "2"},  # Alice nay on B
    {"id": "5", "legislator_id": "2", "vote_id": "20", "vote_type": "2"},  # Bob nay on B
]


def _load_all():
    return (
        load_legislators(LEGISLATORS),
        load_bills(BILLS),
        load_votes(VOTES),
        load_vote_results(VOTE_RESULTS),
    )


def test_legislator_counts():
    legislators, _, votes, vote_results = _load_all()
    rows = {r["id"]: r for r in build_legislator_rows(legislators, vote_results, votes)}

    assert rows[1] == {"id": 1, "name": "Alice", "num_supported_bills": 1, "num_opposed_bills": 1}
    assert rows[2] == {"id": 2, "name": "Bob", "num_supported_bills": 0, "num_opposed_bills": 2}
    assert rows[3] == {"id": 3, "name": "Carol", "num_supported_bills": 1, "num_opposed_bills": 0}
    assert rows[4] == {"id": 4, "name": "Silent", "num_supported_bills": 0, "num_opposed_bills": 0}


def test_bill_counts_and_sponsor_resolution():
    legislators, bills, votes, vote_results = _load_all()
    rows = {r["id"]: r for r in build_bill_rows(bills, legislators, vote_results, votes)}

    assert rows[100]["supporter_count"] == 2
    assert rows[100]["opposer_count"] == 1
    assert rows[100]["primary_sponsor"] == "Alice"

    # sponsor id 999 is absent from legislators
    assert rows[200]["primary_sponsor"] == UNKNOWN_SPONSOR
    assert rows[200]["supporter_count"] == 0
    assert rows[200]["opposer_count"] == 2

    # bill with no vote at all
    assert rows[300]["supporter_count"] == 0
    assert rows[300]["opposer_count"] == 0
    assert rows[300]["primary_sponsor"] == "Bob"


def test_write_csv_round_trip(tmp_path: Path):
    legislators, bills, votes, vote_results = _load_all()
    path = tmp_path / "out" / "legislators.csv"
    write_csv(path, LEGISLATOR_COLUMNS, build_legislator_rows(legislators, vote_results, votes))

    with path.open(newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        assert reader.fieldnames == LEGISLATOR_COLUMNS
        out = {int(r["id"]): r for r in reader}

    assert out[1]["num_supported_bills"] == "1"
    assert out[4]["num_opposed_bills"] == "0"


def test_real_dataset_smoke():
    """Sanity check against the provided files: known totals from the PDF context."""
    data = Path(__file__).resolve().parent.parent / "data"
    legislators = load_legislators(data / "legislators.csv")
    bills = load_bills(data / "bills.csv")
    votes = load_votes(data / "votes.csv")
    vote_results = load_vote_results(data / "vote_results.csv")

    bill_rows = {r["id"]: r for r in build_bill_rows(bills, legislators, vote_results, votes)}

    # Both supplied bills should be present.
    assert set(bill_rows) == {2952375, 2900994}

    # Total support+oppose across each bill should equal the number of
    # vote results for its vote.
    vote_to_bill = {v.id: v.bill_id for v in votes}
    counts_by_bill: dict[int, int] = {}
    for vr in vote_results:
        bid = vote_to_bill[vr.vote_id]
        counts_by_bill[bid] = counts_by_bill.get(bid, 0) + 1

    for bid, total in counts_by_bill.items():
        row = bill_rows[bid]
        assert row["supporter_count"] + row["opposer_count"] == total


def test_bill_columns_match_spec():
    assert BILL_COLUMNS == [
        "id",
        "title",
        "supporter_count",
        "opposer_count",
        "primary_sponsor",
    ]


def test_legislator_columns_match_spec():
    assert LEGISLATOR_COLUMNS == [
        "id",
        "name",
        "num_supported_bills",
        "num_opposed_bills",
    ]
