"""Probe CT registry enrichment for a sample business."""
from src.enrichment.connecticut import ConnecticutRegistryEnricher
from src.models import Lead

lead = Lead(business_name="Dream Developers of Connecticut LLC", source_state="CT")
enriched = ConnecticutRegistryEnricher().enrich(lead)
print("contact:", enriched.contact_name)
print("email:", enriched.email)
print("extra:", enriched.extra)
