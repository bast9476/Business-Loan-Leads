"""Extract Florida UCC API paths from frontend bundle."""
import re
import requests

js = requests.get(
    "https://floridaucc.com/static/js/main.b002c695.js",
    headers={"User-Agent": "Mozilla/5.0"},
    timeout=120,
).text
print("js len", len(js))

for pat in [
    r"publicsearchapi\.[a-zA-Z0-9./_-]+",
    r"https://publicsearchapi[^\"']+",
    r"/api/[a-zA-Z0-9/_-]+",
    r"[A-Za-z]{3,40}Search[A-Za-z]{0,30}",
    r"searchOption[A-Za-z]+",
    r"Organization[A-Za-z]+",
    r"Secured[A-Za-z]+",
    r"Debtor[A-Za-z]+",
]:
    found = sorted(set(re.findall(pat, js)))
    print(f"\n=== {pat} ({len(found)}) ===")
    for item in found[:25]:
        print(" ", item[:140])
