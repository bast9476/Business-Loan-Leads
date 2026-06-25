"""Probe NY UCC secured party search endpoints."""
import re
import requests

session = requests.Session()
session.headers.update(
    {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "text/html,application/xhtml+xml",
    }
)

candidates = [
    "https://appext20.dos.ny.gov/pls/ucc_public/web_search.menu_frame",
    "https://appext20.dos.ny.gov/pls/ucc_public/web_search.business_search",
    "https://appext20.dos.ny.gov/pls/ucc_public/web_search.secured_search",
    "https://appext20.dos.ny.gov/pls/ucc_public/web_search.secured_party_search",
    "https://appext20.dos.ny.gov/pls/ucc_public/web_search.secpty_search",
    "https://appext20.dos.ny.gov/pls/ucc_public/web_search.secptyname_search",
    "https://appext20.dos.ny.gov/pls/ucc_public/web_search.securedparty_search",
]

for url in candidates:
    try:
        r = session.get(url, timeout=25)
        print(r.status_code, url.split("/")[-1], len(r.text))
        if r.ok:
            links = re.findall(r'href="([^"]+)"', r.text, re.I)
            for link in links:
                if "search" in link.lower() or "secured" in link.lower():
                    print("  link", link[:100])
    except Exception as exc:
        print("ERR", url, exc)
