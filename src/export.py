"""Export leads to CSV."""

from __future__ import annotations

import csv
from pathlib import Path

from src.models import Lead

CLIENT_COLUMNS = ["Name", "Phone", "Email", "Business Name"]


def export_csv(leads: list[Lead], output_path: Path) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CLIENT_COLUMNS)
        writer.writeheader()
        for lead in leads:
            writer.writerow(lead.to_row())
    return output_path
