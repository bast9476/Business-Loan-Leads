"""Verify NY UCC debtor search returns results."""
import re
import requests
from bs4 import BeautifulSoup

session = requests.Session()
session.headers["User-Agent"] = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0"

home = session.get("https://ucc-efiling.dos.ny.gov/", timeout=30)
token = BeautifulSoup(home.text, "html.parser").find("form", id="searchForm").find("input", {"name": "__RequestVerificationToken"})["value"]
search_resp = session.post(
    "https://ucc-efiling.dos.ny.gov/OnlineUCCSearch/PublicOnlineUccSearch",
    data={"__RequestVerificationToken": token},
    timeout=30,
)

data = {
    "rdbType": "DebtorName",
    "ddlSearchLogic": "SW",
    "rdbDebtorType": "Organization",
    "UCCSearch_UCCSerach_txtOrgName": "PIZZA",
    "btnSearch": "Search",
}
r = session.post("https://ucc-efiling.dos.ny.gov/OnlineUCCSearch/OnlineUCCSearch", data=data, timeout=60)
m = re.search(r"TotalRowCount\":(\d+)", r.text)
print("TotalRowCount", m.group(1) if m else "?")
m2 = re.search(r"No records found", r.text)
print("no records", bool(m2))
if "tdUCCList" in r.text:
    soup = BeautifulSoup(r.text, "html.parser")
    cell = soup.find(id="tdUCCList")
    if cell:
        print(cell.get_text("\n", strip=True)[:500])
