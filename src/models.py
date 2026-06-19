"""Domain models for the legislative dataset.

Keeping these as frozen dataclasses makes the shape explicit, gives us
equality/hashing for free, and lets static checkers catch typos that a raw
dict would silently allow.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum


class VoteType(IntEnum):
    YEA = 1
    NAY = 2


@dataclass(frozen=True)
class Legislator:
    id: int
    name: str


@dataclass(frozen=True)
class Bill:
    id: int
    title: str
    sponsor_id: int


@dataclass(frozen=True)
class Vote:
    id: int
    bill_id: int


@dataclass(frozen=True)
class VoteResult:
    id: int
    legislator_id: int
    vote_id: int
    vote_type: VoteType
