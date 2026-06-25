"""Probe NY OnlineUCCSearch endpoints."""
import re
import requests

session = requests.Session()
session.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"

url = "https://ucc-efiling.dos.ny.gov/OnlineUCCSearch/PublicOnlineUccSearch"
r = session.get(url, timeout=30)
print("GET", r.status_code, len(r.text), r.url)
open("scripts/_ny_ucc_search.html", "w", encoding="utf-8").write(r.text)

for pat in [r'action="([^"]+)"', r'name="([^"]+)"', r'id="([^"]+)"']:
    items = re.findall(pat, r.text)
    print(pat, items[:30])

if "captcha" in r.text.lower() or "recaptcha" in r.text.lower():
    print("HAS CAPTCHA")

# try POST secured party search
from bs4 import BeautifulSoup

soup = BeautifulSoup(r.text, "html.parser")
form = soup.find("form")
if form:
    print("form action", form.get("action"))
    inputs = {i.get("name"): i.get("value") for i in form.find_all("input") if i.get("name")}
    print("inputs", list(inputs.keys())[:20])
