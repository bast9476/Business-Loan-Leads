"""Probe new NY UCC e-filing lien search."""
import re
import requests

session = requests.Session()
session.headers.update(
    {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
    }
)

for url in [
    "https://ucc-efiling.dos.ny.gov/",
    "https://ucc-efiling.dos.ny.gov/liensearch",
    "https://ucc-efiling.dos.ny.gov/LienSearch",
    "https://ucc-efiling.dos.ny.gov/ucc/search",
    "https://ucc-efiling.dos.ny.gov/search",
]:
    try:
        r = session.get(url, timeout=30, allow_redirects=True)
        print(r.status_code, r.url, len(r.text))
        if r.ok:
            for link in re.findall(r'href="([^"]+)"', r.text)[:20]:
                if any(k in link.lower() for k in ("search", "lien", "ucc")):
                    print(" ", link)
    except Exception as exc:
        print("ERR", url, exc)
