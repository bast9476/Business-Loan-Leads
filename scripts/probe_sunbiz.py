"""Probe Sunbiz search for sample FL debtor names."""
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup

session = requests.Session()
session.headers.update(
    {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "text/html",
    }
)
session.get("https://search.sunbiz.org/Inquiry/CorporationSearch/ByName", timeout=30)

for name in ["EMPIRECITY", "EMPIRE CITY", "J D PARTNERS", "JD PARTNERS"]:
    url = (
        "https://search.sunbiz.org/Inquiry/CorporationSearch/SearchResults/EntityName/"
        f"{quote(name)}/Page1"
    )
    r = session.get(url, timeout=30)
    print(f"\n=== {name} status={r.status_code} len={len(r.text)} ===")
    if r.status_code != 200:
        print(r.text[:300])
        continue
    soup = BeautifulSoup(r.text, "html.parser")
    links = soup.select("a[href*='SearchResultDetail']")
    print(f"detail links: {len(links)}")
    for link in links[:5]:
        print(" ", link.get_text(" ", strip=True)[:70])
