"""Email enrichment via Hunter.io domain search (optional)."""

from __future__ import annotations

import logging
import re
from urllib.parse import urlparse

import requests

logger = logging.getLogger(__name__)


def extract_domain(url: str) -> str:
    url = (url or "").strip()
    if not url:
        return ""
    if "@" in url:
        return url.split("@", 1)[1].lower()
    if not re.match(r"^https?://", url, re.I):
        url = "https://" + url
    host = urlparse(url).netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    return host


class EmailEnricher:
    def __init__(self, hunter_api_key: str | None, timeout: int = 20) -> None:
        self.api_key = (hunter_api_key or "").strip()
        self.timeout = timeout
        self.enabled = bool(self.api_key)

    def lookup_from_website(self, website: str) -> str:
        domain = extract_domain(website)
        if not self.enabled or not domain:
            return ""
        return self._hunter_domain_search(domain)

    def lookup_from_contact(self, *, domain: str, contact_name: str = "") -> str:
        domain = extract_domain(domain)
        if not self.enabled or not domain:
            return ""
        email = self._hunter_domain_search(domain)
        if email or not contact_name:
            return email
        parts = contact_name.strip().split()
        if len(parts) < 2:
            return email
        return self._hunter_email_finder(domain, parts[0], parts[-1]) or email

    def _hunter_domain_search(self, domain: str) -> str:
        try:
            response = requests.get(
                "https://api.hunter.io/v2/domain-search",
                params={"domain": domain, "api_key": self.api_key, "limit": 1},
                timeout=self.timeout,
            )
            if not response.ok:
                logger.debug("Hunter domain-search %s: %s", response.status_code, response.text[:200])
                return ""
            emails = response.json().get("data", {}).get("emails") or []
            if not emails:
                return ""
            return (emails[0].get("value") or "").strip()
        except requests.RequestException as exc:
            logger.warning("Hunter domain search failed: %s", exc)
            return ""

    def _hunter_email_finder(self, domain: str, first_name: str, last_name: str) -> str:
        try:
            response = requests.get(
                "https://api.hunter.io/v2/email-finder",
                params={
                    "domain": domain,
                    "first_name": first_name,
                    "last_name": last_name,
                    "api_key": self.api_key,
                },
                timeout=self.timeout,
            )
            if not response.ok:
                return ""
            return (response.json().get("data", {}).get("email") or "").strip()
        except requests.RequestException:
            return ""
