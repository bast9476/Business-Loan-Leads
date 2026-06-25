"""Colorado UCC open data (Socrata) — same pattern as Connecticut."""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

from src.sources.socrata import SocrataClient

logger = logging.getLogger(__name__)

CO_SECURED = "ap62-sav4"
CO_DEBTOR = "8upq-58vz"
CO_FILING = "wffy-3uut"
CO_BUSINESS = "4ykn-tg5h"
BASE_URL = "https://data.colorado.gov"


class ColoradoOpenDataClient:
    def __init__(self, app_token: str | None = None, timeout: int = 60) -> None:
        self.client = SocrataClient(BASE_URL, app_token=app_token, timeout=timeout)

    def search_secured_party(
        self,
        pattern: str,
        limit: int = 5000,
        file_ids: set[str] | None = None,
    ) -> list[dict[str, Any]]:
        safe = pattern.replace("'", "''")
        where = f"contains(upper(organizationname),'{safe}')"
        if file_ids:
            ids = ",".join(f"'{fid.replace(chr(39), chr(39)*2)}'" for fid in sorted(file_ids)[:200])
            where = f"{where} AND fileid in ({ids})"
        return self.client.resource_get(CO_SECURED, {"$where": where, "$limit": limit})

    def filings_since(self, filed_after: date, limit: int = 50000) -> dict[str, dict[str, Any]]:
        """fileid -> latest filing row (for date filtering without per-row lookups)."""
        where = f"filingdate >= '{filed_after.isoformat()}'"
        by_file: dict[str, dict[str, Any]] = {}
        offset = 0
        page_size = 5000
        while len(by_file) < limit:
            rows = self.client.resource_get(
                CO_FILING,
                {
                    "$where": where,
                    "$limit": page_size,
                    "$offset": offset,
                    "$order": "filingdate DESC",
                },
            )
            if not rows:
                break
            for row in rows:
                fid = str(row.get("fileid") or "").strip()
                if fid and fid not in by_file:
                    by_file[fid] = row
            offset += len(rows)
            if len(rows) < page_size:
                break
        if len(by_file) >= limit:
            logger.warning(
                "CO filings_since hit limit (%s fileids); some older CO filings in window may be missing.",
                limit,
            )
        return by_file

    def debtors_for_file(self, file_id: str, limit: int = 20) -> list[dict[str, Any]]:
        safe = file_id.replace("'", "''")
        where = f"fileid='{safe}'"
        return self.client.resource_get(CO_DEBTOR, {"$where": where, "$limit": limit})

    def filing_for_file(self, file_id: str) -> dict[str, Any] | None:
        safe = file_id.replace("'", "''")
        where = f"fileid='{safe}'"
        rows = self.client.resource_get(
            CO_FILING,
            {"$where": where, "$limit": 1, "$order": "filingdate DESC"},
        )
        return rows[0] if rows else None

    def search_business_by_name(self, name: str, limit: int = 15) -> list[dict[str, Any]]:
        safe = name.replace("'", "''")
        where = f"contains(upper(entityname),'{safe.upper()}')"
        return self.client.resource_get(CO_BUSINESS, {"$where": where, "$limit": limit})
