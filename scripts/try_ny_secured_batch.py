"""Test NY secured party searches."""
import re
import requests
from bs4 import BeautifulSoup

session = requests.Session()
session.headers["User-Agent"] = "Mozilla/5.0"
home = session.get("https://ucc-efiling.dos.ny.gov/", timeout=30)
token = BeautifulSoup(home.text, "html.parser").find("form", id="searchForm").find(
    "input", {"name": "__RequestVerificationToken"}
)["value"]
session.post(
    "https://ucc-efiling.dos.ny.gov/OnlineUCCSearch/PublicOnlineUccSearch",
    data={"__RequestVerificationToken": token},
    timeout=30,
)

for name in ["BANK", "CREDIBLY", "ON DECK CAPITAL", "JPMORGAN"]:
    data = {
        "rdbType": "SecuredParty",
        "ddlSearchLogic": "SW",
        "rdbDebtorType": "Organization",
        "UCCSearch_UCCSerach_txtOrgName": name,
        "btnSearch": "Search",
    }
    r = session.post(
        "https://ucc-efiling.dos.ny.gov/OnlineUCCSearch/OnlineUCCSearch",
        data=data,
        timeout=60,
    )
    no_records = "No records found with your search criteria." in r.text
    tr = re.search(r"TotalRowCount\":(\d+)", r.text)
    has_data = "tdUCCList" in r.text and not no_records
    print(name, "total", tr.group(1) if tr else "?", "no_records", no_records, "has_data", has_data)
