"""HTTP client for Connecticut open data (Socrata) APIs."""

from __future__ import annotations

import logging
import time
from datetime import date
from typing import Any

import requests

logger = logging.getLogger(__name__)

CT_UCC_DATASET = "xfev-8smz"
CT_BUSINESS_MASTER = "n7gp-d28j"
CT_PRINCIPALS = "ka36-64k6"

BASE_URL = "https://data.ct.gov/resource"


class ConnecticutOpenDataClient:
    def __init__(self, app_token: str | None = None, timeout: int = 60) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "BusinessLoanLeads/1.0 (UCC research tool)",
                "Accept": "application/json",
            }
        )
        if app_token:
            self.session.headers["X-App-Token"] = app_token

    def _get(self, dataset: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        url = f"{BASE_URL}/{dataset}.json"
        for attempt in range(4):
            try:
                response = self.session.get(url, params=params, timeout=self.timeout)
                if response.status_code == 500:
                    logger.debug("CT API 500 for %s params=%s", dataset, params)
                    return []
                response.raise_for_status()
                data = response.json()
                if isinstance(data, list):
                    return data
                return []
            except requests.RequestException as exc:
                if attempt == 3:
                    raise
                wait = 2 ** attempt
                logger.warning("Request failed (%s), retry in %ss", exc, wait)
                time.sleep(wait)
        return []

    def search_ucc_by_secured_party(
        self,
        pattern: str,
        limit: int = 5000,
        filed_after: date | None = None,
    ) -> list[dict[str, Any]]:
        # Escape single quotes for SoQL
        safe = pattern.replace("'", "''")
        clauses = [f"contains(upper(sec_party_nm_bus),'{safe}')"]
        if filed_after is not None:
            clauses.append(f"dt_accept >= '{filed_after.isoformat()}'")
        where = " AND ".join(clauses)
        return self._get(
            CT_UCC_DATASET,
            {
                "$where": where,
                "$limit": limit,
                "$order": "dt_accept DESC",
            },
        )

    def fetch_ucc_page(self, offset: int, limit: int = 1000) -> list[dict[str, Any]]:
        return self._get(
            CT_UCC_DATASET,
            {
                "$limit": limit,
                "$offset": offset,
                "$order": "dt_accept DESC",
            },
        )

    def search_business_by_name(self, name: str, limit: int = 10) -> list[dict[str, Any]]:
        safe = name.replace("'", "''")
        where = f"contains(upper(name),'{safe.upper()}')"
        return self._get(CT_BUSINESS_MASTER, {"$where": where, "$limit": limit})

    def get_principals_for_business(self, business_id: str, limit: int = 5) -> list[dict[str, Any]]:
        safe_id = business_id.replace("'", "''")
        where = f"business_id='{safe_id}'"
        return self._get(CT_PRINCIPALS, {"$where": where, "$limit": limit})
