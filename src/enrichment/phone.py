"""Business contact enrichment via Google Places API (optional)."""

from __future__ import annotations

import logging
import re

import requests

logger = logging.getLogger(__name__)


def normalize_phone(value: str) -> str:
    digits = re.sub(r"\D", "", value or "")
    if len(digits) == 11 and digits.startswith("1"):
        digits = digits[1:]
    if len(digits) == 10:
        return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
    return (value or "").strip()


class PhoneEnricher:
    def __init__(self, api_key: str | None, timeout: int = 20) -> None:
        self.api_key = (api_key or "").strip()
        self.timeout = timeout
        self.enabled = bool(self.api_key)

    def lookup(
        self,
        business_name: str,
        *,
        address: str = "",
        city: str = "",
        state: str = "",
        zip_code: str = "",
    ) -> str:
        return self.lookup_details(
            business_name,
            address=address,
            city=city,
            state=state,
            zip_code=zip_code,
        ).get("phone", "")

    def lookup_details(
        self,
        business_name: str,
        *,
        address: str = "",
        city: str = "",
        state: str = "",
        zip_code: str = "",
    ) -> dict[str, str]:
        if not self.enabled or not business_name:
            return {}

        parts = [business_name, address, city, state, zip_code]
        query = ", ".join(p.strip() for p in parts if p and p.strip())
        if not query:
            return {}

        url = "https://places.googleapis.com/v1/places:searchText"
        headers = {
            "Content-Type": "application/json",
            "X-Goog-Api-Key": self.api_key,
            "X-Goog-FieldMask": (
                "places.nationalPhoneNumber,places.internationalPhoneNumber,places.websiteUri"
            ),
        }
        payload = {"textQuery": query, "languageCode": "en"}
        try:
            response = requests.post(url, headers=headers, json=payload, timeout=self.timeout)
            if not response.ok:
                logger.debug("Google Places error %s: %s", response.status_code, response.text[:200])
                return {}
            places = response.json().get("places") or []
            if not places:
                return {}
            place = places[0]
            phone = (place.get("nationalPhoneNumber") or place.get("internationalPhoneNumber") or "").strip()
            website = (place.get("websiteUri") or "").strip()
            result: dict[str, str] = {}
            if phone:
                result["phone"] = normalize_phone(phone)
            if website:
                result["website"] = website
            return result
        except requests.RequestException as exc:
            logger.warning("Google Places lookup failed: %s", exc)
            return {}
