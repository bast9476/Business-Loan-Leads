"""Probe CT business + principal linkage."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import requests

from src.sources.connecticut import ConnecticutOpenDataClient

client = ConnecticutOpenDataClient()
for name in [
    "EDGEWATER HILL PROPERTIES, LLC",
    "Edgewater Hill Apartments LLC",
    "NAV LENDING SERVICES LLC",
]:
    candidates = client.search_business_by_name(name, limit=5)
    print("===", name, "hits", len(candidates))
    for c in candidates[:2]:
        print(" ", c.get("name"), c.get("id"), c.get("status"))
        principals = client.get_principals_for_business(c.get("id") or "")
        print("  principals", len(principals))
        if principals:
            print("  first principal keys", list(principals[0].keys()))
            print("  first principal", principals[0])

# raw principal sample
r = requests.get("https://data.ct.gov/resource/ka36-64k6.json", params={"$limit": 1}, timeout=60)
print("principal dataset alive", bool(r.json()))
