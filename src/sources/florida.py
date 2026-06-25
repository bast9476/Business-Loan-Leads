"""Florida UCC daily bulk downloads via publicsearchapi.floridaucc.com."""

from __future__ import annotations

import csv
import io
import logging
import time
from datetime import date, datetime, timedelta
from typing import Any

import requests

logger = logging.getLogger(__name__)

API_BASE = "https://publicsearchapi.floridaucc.com"
FALLBACK_LAG_DAYS = 6
# Daily bulk pulls beyond this are very slow and often fail mid-run.
FL_MAX_BULK_DAYS = 90


class FloridaUCCClient:
    def __init__(self, timeout: int = 120) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": "BusinessLoanLeads/1.0"})
        self._through_cache: date | None = None

    def filings_completed_through(self) -> date | None:
        if self._through_cache is not None:
            return self._through_cache

        url = f"{API_BASE}/filings-completed-through-date"
        for attempt in range(4):
            try:
                response = self.session.get(url, timeout=self.timeout)
                if response.status_code in {502, 503, 504}:
                    raise requests.HTTPError(
                        f"{response.status_code} from FL UCC status API",
                        response=response,
                    )
                response.raise_for_status()
                payload = response.json().get("payload")
                if not payload:
                    return None
                try:
                    self._through_cache = datetime.fromisoformat(
                        str(payload).replace("Z", "+00:00")
                    ).date()
                except ValueError:
                    return None
                return self._through_cache
            except requests.RequestException as exc:
                if attempt == 3:
                    fallback = date.today() - timedelta(days=FALLBACK_LAG_DAYS)
                    self._through_cache = fallback
                    logger.warning(
                        "FL UCC status API unavailable (%s). "
                        "Using estimated bulk-through date %s; re-run later for fresh FL data.",
                        exc,
                        fallback.isoformat(),
                    )
                    return fallback
                wait = 2 ** attempt
                logger.warning("FL UCC status API error (%s), retry in %ss", exc, wait)
                time.sleep(wait)
        return None

    def _download_url(self, file_type: str, file_date: date) -> str | None:
        params = {
            "downloadType": "Regular",
            "fileType": file_type,
            "fileDate": f"{file_date.isoformat()}T00:00:00",
            "utcOffset": -240,
        }
        response = self.session.get(f"{API_BASE}/Downloads", params=params, timeout=self.timeout)
        if not response.ok:
            return None
        payload = response.json().get("payload")
        return payload if isinstance(payload, str) else None

    def _fetch_csv(self, url: str) -> list[dict[str, str]]:
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        reader = csv.DictReader(io.StringIO(response.text), delimiter="|")
        return list(reader)

    def fetch_daily_bundle(self, file_date: date) -> dict[str, list[dict[str, str]]]:
        bundle: dict[str, list[dict[str, str]]] = {}
        for file_type in ("Secureds", "Debtors", "Filings"):
            url = self._download_url(file_type, file_date)
            if not url:
                logger.warning("No FL %s download for %s", file_type, file_date)
                bundle[file_type.lower()] = []
                continue
            logger.info("Downloading FL %s for %s", file_type, file_date)
            bundle[file_type.lower()] = self._fetch_csv(url)
        return bundle

    def iter_dates(self, max_age_days: int | None) -> list[date]:
        through = self.filings_completed_through() or date.today()
        if not max_age_days:
            # Cap unbounded pulls to 14 days to avoid huge downloads.
            max_age_days = 14
        elif max_age_days > FL_MAX_BULK_DAYS:
            logger.warning(
                "FL bulk API cannot reliably download %s days (timeouts, missing files). "
                "Capping Florida window to %s days — use --state FL --days 365 for a "
                "slow full FL pull, or rely on per-state CT export for 365-day volume.",
                max_age_days,
                FL_MAX_BULK_DAYS,
            )
            max_age_days = FL_MAX_BULK_DAYS
        start = through - timedelta(days=max(0, max_age_days - 1))
        days: list[date] = []
        current = start
        while current <= through:
            days.append(current)
            current += timedelta(days=1)
        return days
