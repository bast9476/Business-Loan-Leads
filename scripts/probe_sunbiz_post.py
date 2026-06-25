"""Try alternate Sunbiz / FL corp lookup endpoints."""
import requests
from bs4 import BeautifulSoup

names = ["EMPIRECITY LLC", "J. D. PARTNERS, LLC"]

session = requests.Session()
session.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"

# POST name search (browser form)
post_url = "https://search.sunbiz.org/Inquiry/CorporationSearch/SearchResults"
for name in names:
    r = session.post(
        post_url,
        data={
            "SearchTerm": name,
            "SearchNameOrder": "ASC",
        },
        timeout=30,
        allow_redirects=True,
    )
    print(name, "POST", r.status_code, r.url[:80], "len", len(r.text))
    if r.status_code == 200 and "Just a moment" not in r.text:
        soup = BeautifulSoup(r.text, "html.parser")
        links = soup.select("a[href*='SearchResultDetail']")
        print("  links", len(links))
        for link in links[:3]:
            print("   ", link.get_text(strip=True)[:60])
