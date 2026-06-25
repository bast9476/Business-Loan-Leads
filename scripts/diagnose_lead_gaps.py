"""Diagnose enrichment gaps for recent 7-day leads."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.enrichment.colorado import ColoradoRegistryEnricher
from src.enrichment.florida import FloridaRegistryEnricher
from src.enrichment.website_email import WebsiteEmailEnricher, guess_domains
from src.models import Lead

CASES = [
    Lead(business_name="Harms and Sons", source_state="FL", state="FL"),
    Lead(business_name="EMPIRECITY LLC", source_state="FL", state="FL"),
    Lead(business_name="J. D. PARTNERS, LLC", city="Jacksonville", source_state="FL", state="FL"),
    Lead(business_name="PALMER LAKE PUB, LLC", city="Palmer Lake", state="CO", source_state="CO"),
]

web = WebsiteEmailEnricher()
fl_reg = FloridaRegistryEnricher()
co_reg = ColoradoRegistryEnricher()

for lead in CASES:
    print("=" * 60)
    print(lead.business_name, f"({lead.source_state})")
    print("  guessed domains:", guess_domains(lead.business_name, city=lead.city, state=lead.state))
    contact = web.lookup_contact(
        lead.business_name, city=lead.city, state=lead.state, contact_name=lead.contact_name
    )
    print("  website contact:", contact)
    if lead.source_state == "FL":
        enriched = fl_reg.enrich(lead)
        print("  FL registry:", enriched.contact_name, enriched.extra.get("registry_match_score"))
    else:
        enriched = co_reg.enrich(lead)
        print("  CO registry:", enriched.contact_name, enriched.extra.get("registry_match_score"))
