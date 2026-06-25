"""Compare lead counts across time windows (no enrichment)."""
from src.pipeline import fetch_leads

for label, kwargs in [
    ("48 hours", {"max_age_hours": 48, "max_age_days": None}),
    ("2 days", {"max_age_days": 2, "max_age_hours": None}),
    ("7 days", {"max_age_days": 7, "max_age_hours": None}),
    ("30 days", {"max_age_days": 30, "max_age_hours": None}),
]:
    leads = fetch_leads(["CT", "FL"], enrich=False, **kwargs)
    ct = sum(1 for l in leads if l.source_state == "CT")
    fl = sum(1 for l in leads if l.source_state == "FL")
    lenders = sorted({l.lender for l in leads})
    print(f"{label:10} total={len(leads):4}  CT={ct:4}  FL={fl:4}  lenders={lenders}")
