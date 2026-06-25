"""Test FL enrichment on sample leads from leads_fl CSV."""
from src.enrichment.florida import FloridaRegistryEnricher
from src.enrichment.website_email import WebsiteEmailEnricher
from src.models import Lead

samples = [
    ("EMPIRECITY LLC", "401 CANCUN CT", "SAINT JOHNS", "FL", "32559"),
    ("J. D. PARTNERS, LLC", "8298 LAKEMONT DRIVE", "JACKSONVILLE", "FL", "32216"),
]

registry = FloridaRegistryEnricher()
web = WebsiteEmailEnricher()

for name, addr, city, state, zip_code in samples:
    lead = Lead(
        business_name=name,
        address=addr,
        city=city,
        state=state,
        zip_code=zip_code,
        lender="Credibly",
        secured_party="CREDIBLY OF ARIZONA LLC",
        filing_number="test",
        filing_date="2026-06-17",
        source_state="FL",
        source="test",
    )
    lead = registry.enrich(lead)
    email = web.lookup(name, city=city, state=state, contact_name=lead.contact_name)
    print(f"\n{name}")
    print(f"  contact: {lead.contact_name!r}")
    print(f"  registry: {lead.extra.get('registry_source')} score={lead.extra.get('registry_match_score')}")
    print(f"  email:   {email!r}")
