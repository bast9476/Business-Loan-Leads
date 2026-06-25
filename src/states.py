"""US state coverage registry for UCC lead pipeline."""

from __future__ import annotations

from pathlib import Path

import yaml

ALL_US_CODES = (
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA",
    "HI", "ID", "IL", "IN", "IA", "KS", "KY", "LA", "ME", "MD",
    "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC",
    "SD", "TN", "TX", "UT", "VT", "VA", "WA", "WV", "WI", "WY", "DC",
)


def _load_config() -> dict:
    path = Path(__file__).resolve().parents[1] / "config" / "states.yaml"
    with path.open(encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def active_states() -> list[str]:
    raw = _load_config().get("states") or {}
    return sorted(
        code
        for code, info in raw.items()
        if isinstance(info, dict) and info.get("status") == "active"
    )


def planned_states() -> list[str]:
    raw = _load_config().get("states") or {}
    return sorted(
        code
        for code, info in raw.items()
        if isinstance(info, dict) and info.get("status") == "planned"
    )


def nationwide_info() -> dict:
    return _load_config().get("nationwide") or {}


def parse_state_list(value: str) -> list[str]:
    text = (value or "").strip()
    if not text or text.upper() == "ALL":
        return active_states()
    codes = [part.strip().upper() for part in text.split(",") if part.strip()]
    active = set(active_states())
    unknown = [code for code in codes if code not in active]
    if unknown:
        planned = set(planned_states())
        blocked = []
        for code in unknown:
            raw = (_load_config().get("states") or {}).get(code) or {}
            if isinstance(raw, dict) and raw.get("status") == "blocked":
                blocked.append(code)
        hints = []
        if unknown:
            hints.append(f"not active yet: {', '.join(sorted(unknown))}")
        if blocked:
            hints.append(f"blocked: {', '.join(blocked)}")
        active_label = ", ".join(active_states()) or "(none)"
        raise ValueError(
            f"Unsupported state(s): {', '.join(unknown)}. "
            f"Active now: {active_label}. "
            + ("; ".join(hints) if hints else "")
        )
    return codes
