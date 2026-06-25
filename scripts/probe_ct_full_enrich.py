import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.enrichment.connecticut import ConnecticutRegistryEnricher
from src.enrichment.website_email import WebsiteEmailEnricher
from src.models import Lead
from src.pipeline import _enrich_lead
from src.enrichment.phone import PhoneEnricher
from src.enrichment.email import EmailEnricher

lead = Lead(
    business_name="EDGEWATER HILL PROPERTIES, LLC",
    city="EAST HAMPTON",
    state="CT",
    source_state="CT",
)
reg = ConnecticutRegistryEnricher().enrich(lead)
print("after registry:", reg.contact_name, reg.email)

full = _enrich_lead(
    lead,
    enrich=True,
    phone_enricher=PhoneEnricher(None),
    email_enricher=EmailEnricher(None),
    website_email_enricher=WebsiteEmailEnricher(),
    registry=ConnecticutRegistryEnricher(),
)
print("after full:", full.contact_name, full.email, full.phone, full.extra.get("email_source"))
