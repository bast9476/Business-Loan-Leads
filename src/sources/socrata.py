"""Shared Socrata open-data client."""

from __future__ import annotations

import logging
import time
from typing import Any

import requests

logger = logging.getLogger(__name__)


class SocrataClient:
    def __init__(self, base_url: str, app_token: str | None = None, timeout: int = 60) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "BusinessLoanLeads/1.0",
                "Accept": "application/json",
            }
        )
        if app_token:
            self.session.headers["X-App-Token"] = app_token

    def resource_get(self, dataset: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        url = f"{self.base_url}/resource/{dataset}.json"
        for attempt in range(4):
            try:
                response = self.session.get(url, params=params, timeout=self.timeout)
                if response.status_code == 500:
                    logger.debug("Socrata 500 for %s params=%s", dataset, params)
                    return []
                response.raise_for_status()
                data = response.json()
                return data if isinstance(data, list) else []
            except requests.RequestException as exc:
                if attempt == 3:
                    raise
                wait = 2 ** attempt
                logger.warning("Socrata request failed (%s), retry in %ss", exc, wait)
                time.sleep(wait)
        return []
