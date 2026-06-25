"""Load lender configuration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class Lender:
    name: str
    patterns: tuple[str, ...]


def load_lenders(config_path: Path | None = None) -> list[Lender]:
    path = config_path or Path(__file__).resolve().parents[1] / "config" / "lenders.yaml"
    with path.open(encoding="utf-8") as handle:
        raw = yaml.safe_load(handle)

    lenders: list[Lender] = []
    for item in raw.get("lenders", []):
        lenders.append(
            Lender(
                name=item["name"],
                patterns=tuple(p.upper() for p in item.get("patterns", [item["name"]])),
            )
        )
    return lenders


def _normalize_name(value: str) -> str:
    return " ".join((value or "").upper().split())


def _pattern_matches(secured_party: str, pattern: str) -> bool:
    """Match pattern as a whole phrase at word boundaries (avoids EWALL matching WALL)."""
    upper = _normalize_name(secured_party)
    pat = _normalize_name(pattern)
    if not upper or not pat:
        return False
    return f" {pat} " in f" {upper} "


def match_lender(secured_party: str, lenders: list[Lender]) -> Lender | None:
    upper = _normalize_name(secured_party)
    if not upper:
        return None
    best: Lender | None = None
    best_len = 0
    for lender in lenders:
        for pattern in lender.patterns:
            if _pattern_matches(upper, pattern) and len(pattern) > best_len:
                best = lender
                best_len = len(pattern)
    return best
