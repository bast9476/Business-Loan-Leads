"""Test NY secured party UCC search POST."""
import re
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta

session = requests.Session()
session.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"

home = session.get("https://ucc-efiling.dos.ny.gov/", timeout=30)
soup = BeautifulSoup(home.text, "html.parser")
token = soup.find("form", id="searchForm").find("input", {"name": "__RequestVerificationToken"})["value"]
search_resp = session.post(
    "https://ucc-efiling.dos.ny.gov/OnlineUCCSearch/PublicOnlineUccSearch",
    data={"__RequestVerificationToken": token},
    timeout=30,
)
soup2 = BeautifulSoup(search_resp.text, "html.parser")
form = soup2.find("form", id="frm_UCCSearch")
if not form:
    raise SystemExit("search form not found")
token_input = form.find("input", {"name": "__RequestVerificationToken"})
if not token_input:
    token_input = form.find("input", {"name": re.compile("RequestVerificationToken", re.I)})
print("token fields", [i.get("name") for i in form.find_all("input")[:15]])
token2 = token_input["value"] if token_input else ""

today = datetime.now().date()
week_ago = today - timedelta(days=7)

data = {
    "__RequestVerificationToken": token2,
    "rdbType": "SecuredParty",
    "ddlSearchLogic": "SW",
    "rdbDebtorType": "Organization",
    "UCCSearch_UCCSerach_txtOrgName": "ON DECK",
    "UCCSearch_UCCSerach_txtOrgID": "",
    "UCCSearch_UCCSerach_selectOrgType": "",
    "ddlLienStatus": "",
    "UCCSearch_UCCSerach_txtFilingDateFrom": "",
    "UCCSearch_UCCSerach_txtFilingDateTo": "",
    "UCCSearch_UCCSerach_txtLapseDateFrom": "",
    "UCCSearch_UCCSerach_txtLapseDateTo": "",
    "btnSearch": "Search",
    "searchType": "",
    "hdnSuffixDesc": "",
}

r = session.post("https://ucc-efiling.dos.ny.gov/OnlineUCCSearch/OnlineUCCSearch", data=data, timeout=60)
print("status", r.status_code, "len", len(r.text))
open("scripts/_ny_search_results.html", "w", encoding="utf-8").write(r.text)

# parse table rows
soup3 = BeautifulSoup(r.text, "html.parser")
table = soup3.find("table", id=re.compile("grid|UCC", re.I)) or soup3.find("table")
rows = table.find_all("tr") if table else []
print("rows", len(rows))
for tr in rows[:8]:
    cols = [c.get_text(strip=True) for c in tr.find_all(["td", "th"])]
    if cols:
        print(cols)
