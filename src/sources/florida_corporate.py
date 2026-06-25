"""Florida Division of Corporations daily corporate filings (SFTP over HTTPS)."""

from __future__ import annotations

import logging
from datetime import date, timedelta
from typing import Iterator

import requests

from src.enrichment.registry import score_business_name_match
from src.models import normalize_business_name

logger = logging.getLogger(__name__)

SFTP_BASE = "https://sftp.floridados.gov/Public/doc/cor"
SFTP_AUTH = ("Public", "PubAccess1845!")
RECORD_LEN = 1440

# Start positions are 1-based in FL docs; slices are 0-based half-open.
CORP_NAME = slice(12, 204)
ADDR1 = slice(220, 262)
CITY = slice(304, 332)
STATE = slice(332, 334)
ZIP_CODE = slice(334, 344)
AGENT_NAME = slice(544, 586)
OFFICER_FIELDS = (
    (slice(673, 677), slice(673, 715)),  # title, name — officer 1 name at 674
)
OFFICER1_NAME = slice(673, 715)


def _field(line: str, spec: slice) -> str:
    return line[spec].strip() if len(line) >= spec.stop else ""


def _parse_record(line: str) -> dict[str, str]:
    officers: list[str] = []
    for title_slice, name_slice in (
        (slice(668, 672), slice(673, 715)),
        (slice(796, 800), slice(801, 843)),
        (slice(924, 928), slice(929, 971)),
    ):
        name = _field(line, name_slice)
        if name and name.upper() not in {o.upper() for o in officers}:
            officers.append(name)

    return {
        "corp_number": _field(line, slice(0, 12)),
        "name": _field(line, CORP_NAME),
        "status": _field(line, slice(204, 205)),
        "address": _field(line, ADDR1),
        "city": _field(line, CITY),
        "state": _field(line, STATE),
        "zip_code": _field(line, ZIP_CODE),
        "agent_name": _field(line, AGENT_NAME),
        "officers": officers,
        "contact_name": officers[0] if officers else _field(line, AGENT_NAME),
    }


class FloridaCorporateDailyClient:
    """Search recent daily corporate filings for entity names and officers."""

    def __init__(self, timeout: int = 120) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.auth = SFTP_AUTH
        self._cache: dict[date, list[dict[str, str]]] = {}

    def _download_day(self, day: date) -> list[dict[str, str]]:
        if day in self._cache:
            return self._cache[day]
        filename = f"{day.strftime('%Y%m%d')}c.txt"
        url = f"{SFTP_BASE}/{filename}"
        try:
            response = self.session.get(url, timeout=self.timeout)
            if not response.ok:
                self._cache[day] = []
                return []
        except requests.RequestException as exc:
            logger.debug("FL corporate daily download failed for %s: %s", day, exc)
            self._cache[day] = []
            return []

        records: list[dict[str, str]] = []
        for line in response.text.splitlines():
            if len(line) < RECORD_LEN:
                continue
            records.append(_parse_record(line))
        self._cache[day] = records
        logger.debug("FL corporate daily %s: %s records", filename, len(records))
        return records

    def iter_days(self, lookback_days: int = 30) -> Iterator[date]:
        today = date.today()
        for offset in range(lookback_days):
            yield today - timedelta(days=offset)

    def search_by_name(self, business_name: str, *, lookback_days: int = 30) -> list[dict[str, str]]:
        if not business_name:
            return []
        matches: list[tuple[float, dict[str, str]]] = []
        for day in self.iter_days(lookback_days):
            for record in self._download_day(day):
                score = score_business_name_match(business_name, record.get("name") or "")
                if score >= 0.85:
                    matches.append((score, record))
        matches.sort(key=lambda item: item[0], reverse=True)
        return [record for _, record in matches]

    def search_by_token(self, token: str, *, lookback_days: int = 30) -> list[dict[str, str]]:
        token_norm = normalize_business_name(token)
        if not token_norm or len(token_norm) < 4:
            return []
        hits: list[dict[str, str]] = []
        for day in self.iter_days(lookback_days):
            for record in self._download_day(day):
                name_norm = normalize_business_name(record.get("name") or "")
                if token_norm in name_norm.split() or token_norm in name_norm:
                    hits.append(record)
        return hits[:15]
