"""New York business registry enrichment via data.ny.gov."""

from __future__ import annotations

from src.enrichment.registry import enrich_from_registry_match, score_business_name_match
from src.models import Lead, normalize_business_name
from src.sources.socrata import SocrataClient

NY_BUSINESS_MASTER = "n9v6-gdp6"


class NewYorkRegistryEnricher:
    def __init__(self, app_token: str | None = None) -> None:
        self.socrata = SocrataClient("https://data.ny.gov", app_token=app_token)

    def enrich(self, lead: Lead) -> Lead:
        if not lead.business_name:
            return lead
        safe = lead.business_name.replace("'", "''")
        where = f"contains(upper(current_entity_name),'{safe.upper()}')"
        candidates = self.socrata.resource_get(NY_BUSINESS_MASTER, {"$where": where, "$limit": 15})
        if not candidates:
            tokens = [t for t in normalize_business_name(lead.business_name).split() if len(t) > 3]
            if tokens:
                where = f"contains(upper(current_entity_name),'{tokens[0]}')"
                candidates = self.socrata.resource_get(NY_BUSINESS_MASTER, {"$where": where, "$limit": 25})

        best = None
        best_score = 0.0
        for candidate in candidates:
            score = score_business_name_match(lead.business_name, candidate.get("current_entity_name") or "")
            if score > best_score:
                best_score = score
                best = candidate

        if not best or best_score < 0.6:
            return lead

        mapped = {
            "name": best.get("current_entity_name") or "",
            "address": best.get("location_address_1") or best.get("dos_process_address_1") or "",
            "city": best.get("location_city") or best.get("dos_process_city") or "",
            "state": best.get("location_state") or best.get("dos_process_state") or "NY",
            "zip_code": best.get("location_zip") or best.get("dos_process_zip") or "",
            "contact_name": best.get("chairman_name") or best.get("dos_process_name") or "",
            "status": best.get("entity_type") or "",
        }
        lead = enrich_from_registry_match(lead, mapped, email_fields=(), address_fields=("address", "city", "state", "zip_code"))
        if mapped["contact_name"] and not lead.contact_name:
            lead.contact_name = mapped["contact_name"]
        lead.extra["registry_match_score"] = round(best_score, 2)
        lead.extra["registry_dos_id"] = best.get("dos_id") or ""
        return lead
