"""New York UCC search via ucc-efiling.dos.ny.gov (public lien search)."""

from __future__ import annotations

import logging
import re
from datetime import date, datetime
from typing import Any

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

BASE = "https://ucc-efiling.dos.ny.gov"


class NewYorkUCCClient:
    """Search NY UCC liens by secured party name.

    Note: As of 2026, the public portal accepts SecuredParty searches but often
    returns zero rows without a paid/subscriber account. Debtor search works.
    This client still attempts secured-party queries so it will work if NY enables them.
    """

    def __init__(self, timeout: int = 60) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                "Accept": "text/html,application/xhtml+xml",
            }
        )

    def _open_public_search(self) -> None:
        home = self.session.get(f"{BASE}/", timeout=self.timeout)
        home.raise_for_status()
        soup = BeautifulSoup(home.text, "html.parser")
        form = soup.find("form", id="searchForm")
        if not form:
            raise RuntimeError("NY UCC home page missing public search form")
        token = form.find("input", {"name": "__RequestVerificationToken"})
        if not token or not token.get("value"):
            raise RuntimeError("NY UCC anti-forgery token missing")
        response = self.session.post(
            f"{BASE}/OnlineUCCSearch/PublicOnlineUccSearch",
            data={"__RequestVerificationToken": token["value"]},
            timeout=self.timeout,
        )
        response.raise_for_status()

    def search_secured_party(
        self,
        pattern: str,
        *,
        filed_after: date | None = None,
        filed_before: date | None = None,
    ) -> list[dict[str, Any]]:
        self._open_public_search()
        data = {
            "rdbType": "SecuredParty",
            "ddlSearchLogic": "SW",
            "rdbDebtorType": "Organization",
            "UCCSearch_UCCSerach_txtOrgName": pattern,
            "UCCSearch_UCCSerach_txtOrgID": "",
            "UCCSearch_UCCSerach_selectOrgType": "",
            "ddlLienStatus": "",
            "UCCSearch_UCCSerach_txtFilingDateFrom": filed_after.strftime("%m/%d/%Y") if filed_after else "",
            "UCCSearch_UCCSerach_txtFilingDateTo": filed_before.strftime("%m/%d/%Y") if filed_before else "",
            "UCCSearch_UCCSerach_txtLapseDateFrom": "",
            "UCCSearch_UCCSerach_txtLapseDateTo": "",
            "btnSearch": "Search",
            "searchType": "",
            "hdnSuffixDesc": "",
        }
        response = self.session.post(
            f"{BASE}/OnlineUCCSearch/OnlineUCCSearch",
            data=data,
            timeout=self.timeout,
        )
        response.raise_for_status()
        if "No records found with your search criteria." in response.text:
            return []
        return self._parse_results(response.text)

    def _parse_results(self, html: str) -> list[dict[str, Any]]:
        soup = BeautifulSoup(html, "html.parser")
        grid = soup.find(id="tdUCCList")
        if not grid:
            return []
        table = grid.find("table")
        if not table:
            return []

        records: list[dict[str, Any]] = []
        rows = table.find_all("tr")
        if not rows:
            return records

        headers = [th.get_text(strip=True).lower() for th in rows[0].find_all(["th", "td"])]
        for row in rows[1:]:
            cells = [td.get_text(" ", strip=True) for td in row.find_all("td")]
            if not cells:
                continue
            item = dict(zip(headers, cells))
            filing_dt = self._parse_ny_datetime(item.get("filing date/time", ""))
            records.append(
                {
                    "lien_number": item.get("lien number", ""),
                    "debtor_name": item.get("debtor name", ""),
                    "debtor_address": item.get("debtor address", ""),
                    "debtor_type": item.get("debtor type", ""),
                    "filing_date": filing_dt,
                    "lapse_date": item.get("lapse date/time", ""),
                    "lien_status": item.get("lien status", ""),
                    "secured_party": "",  # filled by caller
                }
            )
        return records

    @staticmethod
    def _parse_ny_datetime(value: str) -> str:
        value = (value or "").strip()
        if not value:
            return ""
        for fmt in ("%m/%d/%Y %I:%M:%S %p", "%m/%d/%Y"):
            try:
                return datetime.strptime(value, fmt).date().isoformat()
            except ValueError:
                continue
        return value[:10]
