"""Colorado business registry enrichment via data.colorado.gov."""

from __future__ import annotations

from src.enrichment.registry import enrich_from_registry_match, score_business_match
from src.models import Lead, normalize_business_name
from src.sources.colorado import ColoradoOpenDataClient


class ColoradoRegistryEnricher:
    def __init__(self, app_token: str | None = None) -> None:
        self.client = ColoradoOpenDataClient(app_token=app_token)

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
            score = score_business_match(lead.business_name, candidate.get("entityname") or "")
            if score > best_score:
                best_score = score
                best = candidate

        if not best or best_score < 0.6:
            return lead

        agent_first = (best.get("agentfirstname") or "").strip()
        agent_last = (best.get("agentlastname") or "").strip()
        contact_name = " ".join(p for p in (agent_first, agent_last) if p)

        mapped = {
            "address": best.get("principaladdress1") or "",
            "city": best.get("principalcity") or "",
            "state": best.get("principalstate") or "CO",
            "zip_code": best.get("principalzipcode") or "",
            "contact_name": contact_name,
            "status": best.get("entitystatus") or "",
        }
        lead = enrich_from_registry_match(
            lead,
            mapped,
            email_fields=(),
            address_fields=("address", "city", "state", "zip_code"),
        )
        if contact_name and not lead.contact_name:
            lead.contact_name = contact_name.title()
        lead.extra["registry_match_score"] = round(best_score, 2)
        lead.extra["registry_status"] = mapped["status"]
        lead.extra["co_entity_id"] = best.get("entityid") or ""
        return lead
