"""Extract NY UCC e-filing search API hints from HTML/JS."""
import re
import requests

session = requests.Session()
session.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"
html = session.get("https://ucc-efiling.dos.ny.gov/", timeout=30).text
open("scripts/_ny_home.html", "w", encoding="utf-8").write(html)
print("html len", len(html))

for pat in [r"src=\"([^\"]+\.js)\"", r"api[^\"']{0,80}", r"search[^\"']{0,80}", r"lien[^\"']{0,80}"]:
    found = sorted(set(re.findall(pat, html, re.I)))
    print("\n", pat, len(found))
    for x in found[:30]:
        print(" ", x[:120])

js_urls = re.findall(r'src="([^"]+\.js)"', html)
for js_url in js_urls[:5]:
    if js_url.startswith("/"):
        js_url = "https://ucc-efiling.dos.ny.gov" + js_url
    elif not js_url.startswith("http"):
        js_url = "https://ucc-efiling.dos.ny.gov/" + js_url.lstrip("/")
    print("fetch", js_url)
    try:
        js = session.get(js_url, timeout=60).text
        print(" js len", len(js))
        for m in sorted(set(re.findall(r"/api/[A-Za-z0-9_/-]+", js)))[:20]:
            print("  ", m)
        for m in sorted(set(re.findall(r"secured[^\"']{0,40}", js, re.I)))[:15]:
            print("  sec", m)
    except Exception as exc:
        print(" err", exc)
