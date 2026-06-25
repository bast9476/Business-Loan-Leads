"""Connecticut business registry enrichment."""

from __future__ import annotations

from src.enrichment.registry import enrich_from_registry_match, score_business_match
from src.models import Lead, normalize_business_name
from src.sources.connecticut import ConnecticutOpenDataClient
from src.sources.socrata import SocrataClient

CT_BUSINESS_MASTER = "n7gp-d28j"
CT_PRINCIPALS = "ka36-64k6"


class ConnecticutRegistryEnricher:
    def __init__(self, app_token: str | None = None) -> None:
        self.client = ConnecticutOpenDataClient(app_token=app_token)
        self.socrata = SocrataClient("https://data.ct.gov", app_token=app_token)

    def enrich(self, lead: Lead) -> Lead:
        if not lead.business_name:
            return lead
        candidates = self.client.search_business_by_name(lead.business_name, limit=15)
        if not candidates:
            tokens = [t for t in normalize_business_name(lead.business_name).split() if len(t) > 3]
            if tokens:
                candidates = self.client.search_business_by_name(tokens[0], limit=25)

        best = None
        best_score = 0.0
        for candidate in candidates:
            score = score_business_match(lead.business_name, candidate.get("name") or "")
            if score > best_score:
                best_score = score
                best = candidate

        if not best or best_score < 0.6:
            return lead

        lead = enrich_from_registry_match(
            lead,
            best,
            email_fields=("business_email_address", "category_survey_email_address"),
            address_fields=("billingstreet", "billingcity", "billingstate", "billingpostalcode"),
        )
        business_id = best.get("id") or ""
        principals = self.client.get_principals_for_business(business_id) if business_id else []
        if principals and not lead.contact_name:
            lead.contact_name = _principal_name(principals[0])
        if principals and not lead.address:
            principal = principals[0]
            lead.address = (principal.get("business_street_address_1") or "").strip()
            if principal.get("business_street_address_2"):
                unit = (principal.get("business_street_address_2") or "").strip()
                if unit:
                    lead.address = f"{lead.address}, {unit}".strip(", ")
            lead.city = (principal.get("business_city") or lead.city).strip()
            lead.state = (principal.get("business_state") or lead.state).strip()
            lead.zip_code = (principal.get("business_zip_code") or lead.zip_code).strip()
        lead.extra["registry_match_score"] = round(best_score, 2)
        lead.extra["registry_status"] = best.get("status") or ""
        return lead


def _principal_name(record: dict) -> str:
    first = (record.get("firstname") or "").strip()
    last = (record.get("lastname") or "").strip()
    full = (record.get("name__c") or "").strip()
    if first or last:
        return " ".join(p for p in (first, last) if p)
    return full
