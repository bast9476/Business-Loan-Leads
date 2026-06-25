"""Florida business registry enrichment via quarterly + daily corporate filings."""

from __future__ import annotations

import logging

from src.enrichment.registry import enrich_from_registry_match, score_business_name_match
from src.models import Lead, normalize_business_name
from src.sources.florida_corporate import FloridaCorporateDailyClient
from src.sources.florida_corporate_quarterly import FloridaQuarterlyCorporateClient

logger = logging.getLogger(__name__)


class FloridaRegistryEnricher:
    def __init__(self, lookback_days: int = 30) -> None:
        self.daily = FloridaCorporateDailyClient()
        self.quarterly = FloridaQuarterlyCorporateClient()
        self.lookback_days = lookback_days

    def enrich(self, lead: Lead) -> Lead:
        if not lead.business_name:
            return lead

        best = self.quarterly.search_by_name(lead.business_name)
        best_score = 1.0 if best else 0.0

        if not best:
            candidates = self.daily.search_by_name(lead.business_name, lookback_days=self.lookback_days)
            if not candidates:
                tokens = [t for t in normalize_business_name(lead.business_name).split() if len(t) > 3]
                for token in tokens[:2]:
                    candidates.extend(self.daily.search_by_token(token, lookback_days=self.lookback_days))
            for candidate in candidates:
                score = score_business_name_match(lead.business_name, candidate.get("name") or "")
                if score > best_score:
                    best_score = score
                    best = candidate

        if not best or best_score < 0.6:
            logger.debug("FL registry: no corporate match for %s", lead.business_name)
            return lead

        lead = enrich_from_registry_match(
            lead,
            best,
            email_fields=(),
            address_fields=("address", "city", "state", "zip_code"),
        )
        if best.get("contact_name") and not lead.contact_name:
            lead.contact_name = _format_officer_name(best["contact_name"])
        lead.extra["registry_match_score"] = round(best_score, 2)
        lead.extra["registry_status"] = best.get("status") or ""
        lead.extra["registry_source"] = "fl_corporate_quarterly"
        if best.get("corp_number"):
            lead.extra["fl_doc_number"] = best["corp_number"]
        return lead


def _format_officer_name(value: str) -> str:
    value = (value or "").strip()
    if "," in value and value.upper() == value:
        last, first = [p.strip() for p in value.split(",", 1)]
        if first and last:
            return f"{first.title()} {last.title()}"
    return value.title()
