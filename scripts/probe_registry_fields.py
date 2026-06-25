"""One-off probe for registry API field names."""
import requests

for label, url, params in [
    ("CT business", "https://data.ct.gov/resource/n7gp-d28j.json", {"$limit": 1}),
    ("CO business", "https://data.colorado.gov/resource/4ykn-tg5h.json", {"$limit": 1}),
]:
    r = requests.get(url, params=params, timeout=60)
    r.raise_for_status()
    rows = r.json()
    print(label, list(rows[0].keys()) if rows else "empty")
    if rows:
        print("  all keys:", list(rows[0].keys()))
        print("  sample:", rows[0])
