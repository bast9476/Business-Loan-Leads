"""Discover business emails and phones from guessed domains and public web pages (no API key)."""

from __future__ import annotations

import logging
import re
from urllib.parse import urljoin, urlparse

import requests

from src.enrichment.email import extract_domain
from src.enrichment.phone import normalize_phone
from src.models import normalize_business_name

logger = logging.getLogger(__name__)

EMAIL_RE = re.compile(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}")
PHONE_RE = re.compile(
    r"(?<!\d)(?:\+1[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}(?!\d)"
)
TEL_HREF_RE = re.compile(r'href=["\']tel:([^"\']+)["\']', re.I)
SKIP_EMAIL_PREFIXES = (
    "noreply",
    "no-reply",
    "donotreply",
    "mailer-daemon",
    "postmaster",
    "webmaster",
    "support@wix",
    "sentry",
    "example",
)
SKIP_EMAIL_DOMAINS = ("sentry.io", "wixpress.com", "google.com", "facebook.com")


GENERIC_DOMAIN_WORDS = frozenset(
    {
        "partners",
        "partner",
        "enterprise",
        "enterprises",
        "city",
        "group",
        "holdings",
        "services",
        "service",
        "consulting",
        "solutions",
        "company",
        "business",
        "global",
        "national",
        "american",
        "usa",
        "florida",
    }
)


def _significant_tokens(business_name: str) -> list[str]:
    norm = normalize_business_name(business_name)
    return [t for t in norm.split() if len(t) > 2 and t.lower() not in GENERIC_DOMAIN_WORDS]


def guess_domains(business_name: str, *, city: str = "", state: str = "") -> list[str]:
    norm = normalize_business_name(business_name)
    if not norm:
        return []
    tokens = _significant_tokens(business_name)
    compact = norm.replace(" ", "").lower()
    sig_compact = "".join(tokens).lower()
    city_key = re.sub(r"[^a-z0-9]", "", (city or "").lower())
    city_suffix = {"jacksonville": "jax", "jax": "jax", "miami": "mia", "tampa": "tpa"}.get(city_key, "")

    candidates: list[str] = []
    if sig_compact:
        candidates.append(f"{sig_compact}.com")
        candidates.append(f"{sig_compact}.net")
        if city_key in ("jacksonville", "jax"):
            candidates.append(f"{sig_compact}jax.com")
        elif city_suffix:
            candidates.append(f"{sig_compact}{city_suffix}.com")
    elif compact:
        candidates.append(f"{compact}.com")
        if city_key in ("jacksonville", "jax"):
            candidates.append(f"{compact}jax.com")
        elif city_suffix:
            candidates.append(f"{compact}{city_suffix}.com")
    if compact and compact != sig_compact:
        candidates.extend([f"{compact}.com", f"{compact}llc.com"])
    if len(tokens) >= 2:
        candidates.append(f"{''.join(tokens).lower()}.com")

    seen: set[str] = set()
    ordered: list[str] = []
    for domain in candidates:
        domain = domain.lower()
        if domain not in seen and len(domain) > 6 and _domain_matches_business(domain, tokens, compact, sig_compact):
            seen.add(domain)
            ordered.append(domain)
    return ordered[:8]


def _domain_matches_business(domain: str, tokens: list[str], compact: str, sig_compact: str = "") -> bool:
    host = domain.split(".")[0]
    if compact and compact in host:
        return True
    if sig_compact and sig_compact in host:
        return True
    if tokens and any(t.lower() in host for t in tokens):
        return True
    return len(host) >= 10


def _email_ok(email: str) -> bool:
    email = email.lower()
    if any(email.startswith(p) for p in SKIP_EMAIL_PREFIXES):
        return False
    domain = email.split("@")[-1]
    return not any(skip in domain for skip in SKIP_EMAIL_DOMAINS)


def _extract_emails(text: str, preferred_domain: str = "") -> list[str]:
    found: list[str] = []
    for match in EMAIL_RE.findall(text or ""):
        if _email_ok(match):
            found.append(match.lower())
    if preferred_domain:
        found.sort(key=lambda e: (0 if e.endswith(f"@{preferred_domain}") else 1, e))
    deduped: list[str] = []
    seen: set[str] = set()
    for email in found:
        if email not in seen:
            seen.add(email)
            deduped.append(email)
    return deduped


def _email_matches_business(email: str, domain: str) -> bool:
    return email.endswith(f"@{domain}")


def _extract_phones(text: str) -> list[str]:
    found: list[str] = []
    for match in TEL_HREF_RE.findall(text or ""):
        phone = normalize_phone(match)
        if phone:
            found.append(phone)
    for match in PHONE_RE.findall(text or ""):
        phone = normalize_phone(match)
        if phone and phone not in found:
            found.append(phone)
    return found


class WebsiteEmailEnricher:
    def __init__(self, timeout: int = 15) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update(
            {
                "User-Agent": "Mozilla/5.0 (compatible; BusinessLoanLeads/1.0)",
                "Accept": "text/html,application/xhtml+xml",
            }
        )

    def lookup(
        self,
        business_name: str,
        *,
        website: str = "",
        city: str = "",
        state: str = "",
        contact_name: str = "",
    ) -> str:
        return self.lookup_contact(
            business_name,
            website=website,
            city=city,
            state=state,
            contact_name=contact_name,
        ).get("email", "")

    def lookup_contact(
        self,
        business_name: str,
        *,
        website: str = "",
        city: str = "",
        state: str = "",
        contact_name: str = "",
    ) -> dict[str, str]:
        domains: list[str] = []
        if website:
            domain = extract_domain(website)
            if domain:
                domains.append(domain)
        domains.extend(
            d for d in guess_domains(business_name, city=city, state=state) if d not in domains
        )

        for domain in domains:
            contact = self._lookup_domain(domain, contact_name=contact_name)
            if contact.get("email") or contact.get("phone"):
                contact["website"] = f"https://{domain}"
                return contact
        return {}

    def _lookup_domain(self, domain: str, *, contact_name: str = "") -> dict[str, str]:
        result: dict[str, str] = {}
        for scheme in ("https", "http"):
            base = f"{scheme}://{domain}"
            if not self._host_responds(base):
                continue
            for path in ("", "/contact", "/contact-us", "/about", "/about-us"):
                url = urljoin(base + "/", path.lstrip("/"))
                emails, phones = self._scrape_page(url, domain)
                if emails and not result.get("email"):
                    preferred = [e for e in emails if _email_matches_business(e, domain)]
                    if preferred:
                        if contact_name:
                            parts = contact_name.lower().split()
                            for email in preferred:
                                local = email.split("@")[0]
                                if parts and parts[-1][:4] in local:
                                    result["email"] = email
                                    break
                        if not result.get("email"):
                            result["email"] = preferred[0]
                if phones and not result.get("phone"):
                    result["phone"] = phones[0]
                if result.get("email") and result.get("phone"):
                    return result
            if result:
                return result
        return result

    def _host_responds(self, url: str) -> bool:
        try:
            response = self.session.head(url, timeout=self.timeout, allow_redirects=True)
            return response.status_code < 500
        except requests.RequestException:
            try:
                response = self.session.get(url, timeout=self.timeout, allow_redirects=True, stream=True)
                response.close()
                return response.status_code < 500
            except requests.RequestException:
                return False

    def _scrape_page(self, url: str, domain: str) -> tuple[list[str], list[str]]:
        try:
            response = self.session.get(url, timeout=self.timeout, allow_redirects=True)
            if not response.ok:
                return [], []
            text = response.text
            return _extract_emails(text, preferred_domain=domain), _extract_phones(text)
        except requests.RequestException as exc:
            logger.debug("Web contact scrape failed for %s: %s", url, exc)
            return [], []
