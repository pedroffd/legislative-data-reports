# Quorum Coding Challenge — Legislative Data

A small Python program that consumes the four legislative CSVs in `data/` and
produces two summary reports in `output/`:

- `legislators-support-oppose-count.csv` — one row per legislator with the
  number of bills they voted yea on and the number they voted nay on.
- `bills.csv` — one row per bill with the count of supporters, the count of
  opposers, and the name of the primary sponsor (or `Unknown` if the sponsor
  is not present in the legislators file).

## Project layout

```
.
├── data/                       # Input CSVs (bills, legislators, votes, vote_results)
├── output/                     # Generated reports (created on first run)
├── src/
│   ├── models.py               # Domain dataclasses + VoteType enum
│   ├── loader.py               # CSV → models
│   ├── report.py               # Aggregation + CSV writer
│   └── cli.py                  # `python -m src.cli` entry point
└── tests/
    └── test_report.py          # Unit + smoke tests
```

## Running

The program uses only the Python 3.10+ standard library. Tests need `pytest`.

```bash
# 1. (optional) create a virtualenv for the test dependency
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

# 2. generate the reports
python -m src.cli                      # reads ./data, writes ./output
python -m src.cli --data ./data --out ./output   # explicit paths

# 3. run the tests
pytest -v
```

The provided dataset produces these results (verified manually against the
input files):

| Bill | Supporters | Opposers | Primary sponsor |
|---|---|---|---|
| H.R. 5376: Build Back Better Act | 6 | 13 | Rep. John Yarmuth (D-KY-3) |
| H.R. 3684: Infrastructure Investment and Jobs Act | 13 | 6 | Unknown |

The sponsor of the Infrastructure bill (id `400100`) is not in
`legislators.csv`, so it is reported as `Unknown`, matching the spec.
Yarmuth, who sponsored Build Back Better, did not cast a vote on either
bill in the dataset, so his counts are `0` and `0` — also expected behaviour.

## Write-up

### 1. Time complexity and tradeoffs

Let `L`, `B`, `V`, `R` be the row counts of `legislators.csv`, `bills.csv`,
`votes.csv`, and `vote_results.csv`.

- Loading is `O(L + B + V + R)` (one pass per file).
- Aggregation (`_tally_votes`) is `O(V + R)`: one dict for `vote_id → bill_id`,
  then a single pass over vote results incrementing two counter dicts keyed
  by legislator id and bill id.
- Emission is `O(L)` and `O(B)` because we iterate the master lists in order
  and look up counts in `O(1)`.

Total: **`O(L + B + V + R)` time, `O(L + B + V)` memory.**

Tradeoffs:

- I load every file fully into memory rather than streaming the join. With a
  few hundred thousand rows that is still under a megabyte, and the
  resulting code is dramatically easier to read and test. For genuinely
  large datasets I would switch the loaders back to generators and stream
  `vote_results` directly into the counters — the public API of
  `build_*_rows` already takes `Iterable`, so the change is local.
- I kept two separate counter dicts (legislator and bill) inside one pass
  over vote results so neither report has to scan the data twice.
- `_tally_votes` runs once per report rather than being memoised across both.
  For two reports on a dataset of this size that is a non-issue; the
  cleaner separation between the two builder functions is worth more than
  the duplicated pass. If profiling ever flagged it, a tiny `lru_cache`
  shim or a single `Report` object that pre-computes both buckets would
  remove the duplication without changing the public API.

### 2. Adding future columns ("Bill Voted On Date", "Co-Sponsors", …)

The flow is `CSV → dataclass → aggregator → row dict → CSV`. New columns
fall naturally into one of those steps:

- **Pure passthrough column** (e.g. "Bill Voted On Date" stored on the
  `votes.csv` row): add the field to the `Vote` dataclass, pull it in
  `load_votes`, and include it in `build_bill_rows`. No aggregation
  change.
- **New many-to-many relationship** (e.g. "Co-Sponsors"): add a new input
  file `bill_cosponsors.csv` with its own loader, build a
  `bill_id → list[legislator_id]` index, and join it during
  `build_bill_rows`. The `Bill` dataclass stays untouched; the join lives
  in one place.
- **New derived counter** (e.g. "Number of party-line votes"): extend the
  `Tally` dataclass with another field and call its method from
  `_tally_votes`. Both reports automatically pick it up if they want it.

The output column list (`BILL_COLUMNS`, `LEGISLATOR_COLUMNS`) is a single
constant per report, so changing the schema is one edit and the `DictWriter`
takes care of the rest.

### 3. What if the input were a list of legislators or bills instead of CSVs?

The reporting layer already takes plain `Iterable`s of dataclasses — the
CSV reader is just one possible source. To support a different input I would:

1. Add a thin adapter (`from_api`, `from_db`, …) next to the existing
   `load_*` helpers that yields the same dataclass instances.
2. Call `build_legislator_rows` / `build_bill_rows` exactly as before.
3. Either write the CSV with `write_csv` or return the row dicts directly
   to whatever caller (HTTP endpoint, JSON response, etc.) needs them.

In other words, no aggregation code changes — the I/O boundary moves and
everything inside stays put. If the caller wants to filter to just a
subset of legislators or bills, they pass that filtered iterable into the
builder and the report only includes those rows.

### 4. Time spent

Roughly 90 minutes end-to-end, including reading the brief, sanity-checking
the dataset, structuring the modules, writing tests, and writing this
document.

## Correctness checks performed

- `tests/test_report.py` exercises the aggregator against a hand-built
  fixture where the expected per-legislator and per-bill counts are
  obvious by inspection.
- A smoke test loads the real `data/` files and asserts that
  `supporter_count + opposer_count` for each bill equals the number of
  vote results associated with that bill's vote — an invariant that would
  catch a stray double-count or dropped row.
- The fallback to `Unknown` for missing sponsors and the
  zero-counts-for-non-voters cases are both covered by tests, and they
  match the spec-prescribed wording.
- Cross-checked the generated `output/bills.csv` totals against
  `vote_results.csv` by hand: yea/nay counts per bill match.
