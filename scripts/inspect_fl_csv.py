"""Inspect Florida daily UCC CSV schemas."""
import csv
import io
import requests

session = requests.Session()
session.headers["User-Agent"] = "BusinessLoanLeads/1.0"

params = {
    "downloadType": "Regular",
    "fileType": "Secureds",
    "fileDate": "2026-06-17T00:00:00",
    "utcOffset": -240,
}
meta = session.get("https://publicsearchapi.floridaucc.com/Downloads", params=params, timeout=30).json()
url = meta["payload"]
print("url", url[:80], "...")
text = session.get(url, timeout=120).text
reader = csv.DictReader(io.StringIO(text), delimiter="|")
rows = list(reader)
print("columns", reader.fieldnames)
print("rows", len(rows))
for row in rows[:3]:
    print(row)
# find credibly
for row in rows:
    name = (row.get("SecName") or "").upper()
    if "CREDIBLY" in name or "LENDIO" in name or "FORWARD FINANCING" in name:
        print("MATCH", row)
