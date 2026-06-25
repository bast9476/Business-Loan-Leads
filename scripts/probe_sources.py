"""Temporary probe script for FL/NY UCC endpoints."""
import re
import requests

s = requests.Session()
s.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"

print("=== FL search page ===")
r = s.get("https://floridaucc.com/search", timeout=30)
print("status", r.status_code, "len", len(r.text))
for pat in [r"fetch\(['\"]([^'\"]+)", r"axios\.[a-z]+\(['\"]([^'\"]+)", r"/UCC[^'\"]+", r"searchOption[^'\"]*"]:
    found = set(re.findall(pat, r.text, re.I))
    for x in list(found)[:15]:
        print(" ", x[:100])

print("\n=== NY pages ===")
for slug in [
    "web_search.menu_frame",
    "web_search.business_search",
    "web_search.secured_search",
    "web_search.secured_party_search",
    "web_search.sp_search",
    "web_search.securedparty_search",
    "web_search.filenum_date_search",
]:
    url = f"https://appext20.dos.ny.gov/pls/ucc_public/{slug}"
    try:
        rr = s.get(url, timeout=20)
        title = re.search(r"<title>([^<]+)", rr.text, re.I)
        print(rr.status_code, slug, title.group(1)[:60] if title else "no title", "len", len(rr.text))
    except Exception as exc:
        print("ERR", slug, exc)
