"""Try NY public UCC search POST without login."""
import re
import requests
from bs4 import BeautifulSoup

session = requests.Session()
session.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"

home = session.get("https://ucc-efiling.dos.ny.gov/", timeout=30)
soup = BeautifulSoup(home.text, "html.parser")
form = soup.find("form", id="searchForm")
token = form.find("input", {"name": "__RequestVerificationToken"})["value"]
print("token", token[:20], "...")

r = session.post(
    "https://ucc-efiling.dos.ny.gov/OnlineUCCSearch/PublicOnlineUccSearch",
    data={"__RequestVerificationToken": token},
    timeout=30,
)
print("POST status", r.status_code, "len", len(r.text), "url", r.url)
open("scripts/_ny_ucc_search_result.html", "w", encoding="utf-8").write(r.text)

if "secured" in r.text.lower():
    print("found secured in page")
for m in re.findall(r'name="([^"]+)"', r.text)[:40]:
    print(" field", m)
