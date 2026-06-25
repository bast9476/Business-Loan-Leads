"""Multi-state UCC lead pipeline."""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone

from src.enrichment.colorado import ColoradoRegistryEnricher
from src.enrichment.connecticut import ConnecticutRegistryEnricher
from src.enrichment.florida import FloridaRegistryEnricher
from src.enrichment.email import EmailEnricher
from src.enrichment.phone import PhoneEnricher
from src.enrichment.website_email import WebsiteEmailEnricher
from src.enrichment.ucc_records import ucc_record_to_lead_co, ucc_record_to_lead_ct, ucc_record_to_lead_fl
from src.lenders import Lender, load_lenders, match_lender
from src.models import Lead, debtor_display_name
from src.sources.colorado import ColoradoOpenDataClient
from src.sources.connecticut import ConnecticutOpenDataClient
from src.sources.florida import FloridaUCCClient

logger = logging.getLogger(__name__)


def _dedupe_key(lead: Lead) -> tuple[str, str, str, str]:
    return (
        lead.source_state,
        lead.filing_number,
        lead.business_name.upper(),
        lead.secured_party.upper(),
    )


def _filed_after_date(
    *,
    max_age_days: int | None = None,
    max_age_hours: int | None = None,
) -> date | None:
    """Earliest filing date to request from APIs (local filter may still apply)."""
    now = datetime.now(timezone.utc)
    if max_age_hours:
        return (now - timedelta(hours=max_age_hours)).date()
    if max_age_days:
        return (now - timedelta(days=max_age_days)).date()
    return None


def _within_max_age(
    filing_date: str,
    *,
    max_age_days: int | None = None,
    max_age_hours: int | None = None,
) -> bool:
    if (not max_age_days and not max_age_hours) or not filing_date:
        return True
    try:
        filed = datetime.fromisoformat(filing_date.replace("Z", "+00:00"))
        if filed.tzinfo is None:
            filed = filed.replace(tzinfo=timezone.utc)
    except ValueError:
        return True
    now = datetime.now(timezone.utc)
    if max_age_hours:
        return filed >= now - timedelta(hours=max_age_hours)
    cutoff = now.date() - timedelta(days=max_age_days or 0)
    return filed.date() >= cutoff


def _fl_debtor_priority(debtor: dict[str, str]) -> int:
    name = (debtor.get("DebName") or "").upper()
    score = len(name)
    if " LLC" in name or name.endswith(" LLC"):
        score += 20
    if " INC" in name or name.endswith(" INC"):
        score += 15
    if " CORP" in name:
        score += 10
    if debtor.get("DebNameFormat") == "C":
        score += 5
    return score


def _enrich_lead(
    lead: Lead,
    *,
    enrich: bool,
    phone_enricher: PhoneEnricher | None,
    email_enricher: EmailEnricher | None,
    website_email_enricher: WebsiteEmailEnricher | None,
    registry,
) -> Lead:
    if enrich and registry is not None:
        lead = registry.enrich(lead)
    if enrich and phone_enricher and phone_enricher.enabled:
        details = phone_enricher.lookup_details(
            lead.business_name,
            address=lead.address,
            city=lead.city,
            state=lead.state,
            zip_code=lead.zip_code,
        )
        if details.get("phone") and not lead.phone:
            lead.phone = details["phone"]
            lead.extra["phone_source"] = "google_places"
        if details.get("website"):
            lead.extra["website"] = details["website"]

    website = lead.extra.get("website", "")
    if enrich and website_email_enricher is not None and (not lead.email or not lead.phone):
        contact = website_email_enricher.lookup_contact(
            lead.business_name,
            website=website,
            city=lead.city,
            state=lead.state,
            contact_name=lead.contact_name,
        )
        if contact.get("website") and not website:
            lead.extra["website"] = contact["website"]
            website = contact["website"]
        if contact.get("email") and not lead.email:
            lead.email = contact["email"]
            lead.extra["email_source"] = "website"
        if contact.get("phone") and not lead.phone:
            lead.phone = contact["phone"]
            lead.extra["phone_source"] = "website"

    if enrich and not lead.email:
        website = lead.extra.get("website", "")
        if email_enricher and email_enricher.enabled:
            email = email_enricher.lookup_from_contact(
                domain=website,
                contact_name=lead.contact_name,
            ) if website else ""
            if not email and website:
                email = email_enricher.lookup_from_website(website)
            if email:
                lead.email = email
                lead.extra["email_source"] = "hunter"
    return lead


def fetch_connecticut_leads(
    *,
    lenders: list[Lender] | None = None,
    max_age_days: int | None = None,
    max_age_hours: int | None = 48,
    enrich: bool = True,
    app_token: str | None = None,
    google_places_api_key: str | None = None,
    hunter_api_key: str | None = None,
    limit_per_pattern: int = 5000,
) -> list[Lead]:
    lenders = lenders or load_lenders()
    client = ConnecticutOpenDataClient(app_token=app_token)
    registry = ConnecticutRegistryEnricher(app_token=app_token) if enrich else None
    phone = PhoneEnricher(google_places_api_key) if enrich else PhoneEnricher(None)
    email = EmailEnricher(hunter_api_key) if enrich else EmailEnricher(None)
    website_email = WebsiteEmailEnricher() if enrich else None
    seen: set[tuple[str, str, str, str]] = set()
    leads: list[Lead] = []

    filed_after = _filed_after_date(max_age_days=max_age_days, max_age_hours=max_age_hours)
    patterns_done: set[str] = set()
    raw_total = 0
    matched_total = 0
    for lender in lenders:
        for pattern in lender.patterns:
            if pattern in patterns_done:
                continue
            patterns_done.add(pattern)
            logger.info("CT UCC secured party pattern: %s (%s)", pattern, lender.name)
            records = client.search_ucc_by_secured_party(
                pattern,
                limit=limit_per_pattern,
                filed_after=filed_after,
            )
            raw_total += len(records)
            logger.info("  -> %s raw filings", len(records))
            if enrich and records:
                logger.info("  -> enriching %s CT filing(s)...", len(records))

            for record in records:
                secured = (record.get("sec_party_nm_bus") or "").strip()
                if not secured:
                    secured = " ".join(
                        p
                        for p in (
                            (record.get("sec_party_nm_first") or "").strip(),
                            (record.get("sec_party_nm_last") or "").strip(),
                        )
                        if p
                    )
                matched = match_lender(secured, lenders)
                if not matched or not debtor_display_name(record):
                    continue
                matched_total += 1

                lead = ucc_record_to_lead_ct(record, matched.name)
                if not _within_max_age(lead.filing_date, max_age_days=max_age_days, max_age_hours=max_age_hours):
                    continue
                key = _dedupe_key(lead)
                if key in seen:
                    continue
                seen.add(key)
                leads.append(
                    _enrich_lead(
                        lead,
                        enrich=enrich,
                        phone_enricher=phone,
                        email_enricher=email,
                        website_email_enricher=website_email,
                        registry=registry,
                    )
                )
                if enrich and len(leads) % 5 == 0:
                    logger.info("CT: enriched %s leads so far...", len(leads))

    window = f"{max_age_hours}h" if max_age_hours else (f"{max_age_days}d" if max_age_days else "all")
    logger.info(
        "CT: %s raw filings, %s lender-matched, %s leads after date filter (%s)",
        raw_total,
        matched_total,
        len(leads),
        window,
    )
    return sorted(leads, key=lambda item: item.filing_date or "", reverse=True)


def fetch_florida_leads(
    *,
    lenders: list[Lender] | None = None,
    max_age_days: int | None = None,
    max_age_hours: int | None = 48,
    enrich: bool = True,
    google_places_api_key: str | None = None,
    hunter_api_key: str | None = None,
) -> list[Lead]:
    lenders = lenders or load_lenders()
    client = FloridaUCCClient()
    registry = FloridaRegistryEnricher() if enrich else None
    phone = PhoneEnricher(google_places_api_key) if enrich else PhoneEnricher(None)
    email = EmailEnricher(hunter_api_key) if enrich else EmailEnricher(None)
    website_email = WebsiteEmailEnricher() if enrich else None
    seen: set[tuple[str, str, str]] = set()
    leads: list[Lead] = []

    if max_age_hours:
        days = max(1, (max_age_hours + 23) // 24)
    elif max_age_days:
        days = max_age_days
    else:
        days = None

    through = client.filings_completed_through()
    if through and (max_age_hours or max_age_days):
        lag_days = (date.today() - through).days
        if lag_days > 0:
            logger.warning(
                "FL UCC bulk files are only complete through %s (%s day(s) behind today). "
                "Filings newer than that are not in the download feed yet.",
                through.isoformat(),
                lag_days,
            )

    secured_matched = 0
    for file_date in client.iter_dates(days):
        bundle = client.fetch_daily_bundle(file_date)
        secured_rows = bundle.get("secureds") or []
        debtor_rows = bundle.get("debtors") or []
        filing_rows = bundle.get("filings") or []

        debtors_by_ucc: dict[str, list[dict[str, str]]] = {}
        for row in debtor_rows:
            debtors_by_ucc.setdefault(row.get("Ucc1FilingNumber", ""), []).append(row)
        filings_by_ucc = {row.get("Ucc1FilingNumber", ""): row for row in filing_rows}

        for secured in secured_rows:
            secured_name = (secured.get("SecName") or "").strip()
            matched = match_lender(secured_name, lenders)
            if not matched:
                continue
            secured_matched += 1
            ucc = secured.get("Ucc1FilingNumber") or ""
            filing = filings_by_ucc.get(ucc, {})
            debtors = debtors_by_ucc.get(ucc, [])
            if not debtors:
                continue
            debtor = max(debtors, key=_fl_debtor_priority)
            lead = ucc_record_to_lead_fl(
                debtor=debtor,
                secured=secured,
                filing=filing,
                lender_name=matched.name,
            )
            if not lead.business_name:
                continue
            if not _within_max_age(lead.filing_date, max_age_days=max_age_days, max_age_hours=max_age_hours):
                continue
            key = (lead.source_state, lead.filing_number, lead.secured_party.upper())
            if key in seen:
                continue
            seen.add(key)
            leads.append(
                _enrich_lead(
                    lead,
                    enrich=enrich,
                    phone_enricher=phone,
                    email_enricher=email,
                    website_email_enricher=website_email,
                    registry=registry,
                )
            )

    window = f"{max_age_hours}h" if max_age_hours else (f"{max_age_days}d" if max_age_days else "all")
    logger.info(
        "FL: %s secured-party rows matched lenders, %s leads after date filter (%s)",
        secured_matched,
        len(leads),
        window,
    )
    return sorted(leads, key=lambda item: item.filing_date or "", reverse=True)


def fetch_colorado_leads(
    *,
    lenders: list[Lender] | None = None,
    max_age_days: int | None = None,
    max_age_hours: int | None = 48,
    enrich: bool = True,
    app_token: str | None = None,
    google_places_api_key: str | None = None,
    hunter_api_key: str | None = None,
) -> list[Lead]:
    lenders = lenders or load_lenders()
    client = ColoradoOpenDataClient(app_token=app_token)
    registry = ColoradoRegistryEnricher(app_token=app_token) if enrich else None
    phone = PhoneEnricher(google_places_api_key) if enrich else PhoneEnricher(None)
    email = EmailEnricher(hunter_api_key) if enrich else EmailEnricher(None)
    website_email = WebsiteEmailEnricher() if enrich else None
    seen: set[tuple[str, str, str]] = set()
    leads: list[Lead] = []

    filed_after = _filed_after_date(max_age_days=max_age_days, max_age_hours=max_age_hours)
    recent_filings: dict[str, dict] | None = None
    if filed_after is not None:
        recent_filings = client.filings_since(filed_after)
        logger.info("CO: %s filings since %s", len(recent_filings), filed_after.isoformat())

    patterns_done: set[str] = set()
    secured_matched = 0
    skipped_old = 0
    files_processed: set[str] = set()
    for lender in lenders:
        for pattern in lender.patterns:
            if pattern in patterns_done:
                continue
            patterns_done.add(pattern)
            logger.info("CO UCC secured party pattern: %s (%s)", pattern, lender.name)
            search_ids = set(recent_filings.keys()) if recent_filings is not None else None
            if search_ids is not None and len(search_ids) > 200:
                secured_rows = client.search_secured_party(pattern)
            else:
                secured_rows = client.search_secured_party(pattern, file_ids=search_ids)
            logger.info("  -> %s secured-party rows", len(secured_rows))

            for secured in secured_rows:
                secured_name = (secured.get("organizationname") or "").strip()
                matched = match_lender(secured_name, lenders)
                if not matched:
                    continue
                file_id = str(secured.get("fileid") or "").strip()
                if not file_id:
                    continue
                if recent_filings is not None and file_id not in recent_filings:
                    skipped_old += 1
                    continue
                if file_id in files_processed:
                    continue
                files_processed.add(file_id)
                secured_matched += 1
                filing = recent_filings.get(file_id) if recent_filings else client.filing_for_file(file_id)
                debtors = client.debtors_for_file(file_id)
                if not debtors:
                    continue
                debtor = debtors[0]
                lead = ucc_record_to_lead_co(
                    debtor=debtor,
                    secured=secured,
                    filing=filing,
                    lender_name=matched.name,
                )
                if not lead.business_name:
                    continue
                if not _within_max_age(lead.filing_date, max_age_days=max_age_days, max_age_hours=max_age_hours):
                    continue
                key = (lead.source_state, lead.filing_number or file_id, lead.secured_party.upper())
                if key in seen:
                    continue
                seen.add(key)
                leads.append(
                    _enrich_lead(
                        lead,
                        enrich=enrich,
                        phone_enricher=phone,
                        email_enricher=email,
                        website_email_enricher=website_email,
                        registry=registry,
                    )
                )

    window = f"{max_age_hours}h" if max_age_hours else (f"{max_age_days}d" if max_age_days else "all")
    if skipped_old:
        logger.info("CO: skipped %s secured-party rows outside %s window", skipped_old, window)
    logger.info("CO: %s filings matched lenders, %s leads (%s)", secured_matched, len(leads), window)
    return sorted(leads, key=lambda item: item.filing_date or "", reverse=True)


def merge_leads(leads: list[Lead]) -> list[Lead]:
    """Dedupe and sort leads from multiple state runs."""
    seen: set[tuple[str, str, str, str]] = set()
    merged: list[Lead] = []
    for lead in sorted(leads, key=lambda item: item.filing_date or "", reverse=True):
        key = _dedupe_key(lead)
        if key in seen:
            continue
        seen.add(key)
        merged.append(lead)
    return merged


def fetch_leads(
    states: list[str],
    *,
    lenders: list[Lender] | None = None,
    max_age_days: int | None = None,
    max_age_hours: int | None = 48,
    enrich: bool = True,
    app_token: str | None = None,
    google_places_api_key: str | None = None,
    hunter_api_key: str | None = None,
) -> list[Lead]:
    lenders = lenders or load_lenders()
    all_leads: list[Lead] = []
    normalized = [s.upper() for s in states]

    if "CT" in normalized:
        all_leads.extend(
            fetch_connecticut_leads(
                lenders=lenders,
                max_age_days=max_age_days,
                max_age_hours=max_age_hours,
                enrich=enrich,
                app_token=app_token,
                google_places_api_key=google_places_api_key,
                hunter_api_key=hunter_api_key,
            )
        )
    if "FL" in normalized:
        all_leads.extend(
            fetch_florida_leads(
                lenders=lenders,
                max_age_days=max_age_days,
                max_age_hours=max_age_hours,
                enrich=enrich,
                google_places_api_key=google_places_api_key,
                hunter_api_key=hunter_api_key,
            )
        )
    if "CO" in normalized:
        all_leads.extend(
            fetch_colorado_leads(
                lenders=lenders,
                max_age_days=max_age_days,
                max_age_hours=max_age_hours,
                enrich=enrich,
                app_token=app_token,
                google_places_api_key=google_places_api_key,
                hunter_api_key=hunter_api_key,
            )
        )
    # Final dedupe across states
    return merge_leads(all_leads)
