"""Shared types and utilities."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any


@dataclass
class Lead:
    """Normalized lead record for export."""

    business_name: str
    contact_name: str = ""
    phone: str = ""
    email: str = ""
    address: str = ""
    city: str = ""
    state: str = ""
    zip_code: str = ""
    lender: str = ""
    secured_party: str = ""
    filing_number: str = ""
    filing_date: str = ""
    source_state: str = ""
    source: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def to_row(self) -> dict[str, str]:
        return {
            "Name": self.contact_name,
            "Phone": self.phone,
            "Email": self.email,
            "Business Name": self.business_name,
        }


def normalize_business_name(name: str) -> str:
    """Normalize a business name for fuzzy matching."""
    if not name:
        return ""
    text = unicodedata.normalize("NFKD", name.upper())
    text = text.replace("&", " AND ")
    text = re.sub(r"[^A-Z0-9 ]+", " ", text)
    text = re.sub(
        r"\b(LLC|L L C|INC|CORP|CORPORATION|CO|COMPANY|LTD|LP|LLP|PLLC)\b",
        " ",
        text,
    )
    return re.sub(r"\s+", " ", text).strip()


def parse_iso_date(value: str | None) -> str:
    if not value:
        return ""
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        return value[:10] if len(value) >= 10 else value


def debtor_display_name(record: dict[str, Any]) -> str:
    business = (record.get("debtor_nm_bus") or "").strip()
    if business:
        return business
    parts = [
        (record.get("debtor_nm_first") or "").strip(),
        (record.get("debtor_nm_last") or "").strip(),
    ]
    return " ".join(p for p in parts if p)
