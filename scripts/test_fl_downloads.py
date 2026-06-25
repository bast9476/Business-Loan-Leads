"""Test Florida UCC Downloads API parameters."""
import requests
from datetime import date, timedelta

BASE = "https://publicsearchapi.floridaucc.com"
session = requests.Session()
session.headers["User-Agent"] = "BusinessLoanLeads/1.0"

r = session.get(f"{BASE}/filings-completed-through-date", timeout=30)
through = r.json().get("payload", "")
print("through", through)

for download_type in ["Regular", "Full"]:
    for file_type in ["Secureds", "Debtors", "Filings", "Events"]:
        params = {
            "downloadType": download_type,
            "fileType": file_type,
            "fileDate": "2026-06-17T00:00:00",
            "utcOffset": -240,
        }
        rr = session.get(f"{BASE}/Downloads", params=params, timeout=30)
        if rr.status_code == 200:
            print("OK", params, rr.text[:200])
