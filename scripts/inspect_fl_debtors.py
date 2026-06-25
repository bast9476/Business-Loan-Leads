"""Inspect FL debtors and filings CSV."""
import csv
import io
import requests

session = requests.Session()
session.headers["User-Agent"] = "BusinessLoanLeads/1.0"
base = "https://publicsearchapi.floridaucc.com"
params_base = {"downloadType": "Regular", "fileDate": "2026-06-17T00:00:00", "utcOffset": -240}

for ft in ["Debtors", "Filings"]:
    params = {**params_base, "fileType": ft}
    url = session.get(f"{base}/Downloads", params=params, timeout=30).json()["payload"]
    text = session.get(url, timeout=120).text
    reader = csv.DictReader(io.StringIO(text), delimiter="|")
    rows = list(reader)
    print(ft, "cols", reader.fieldnames)
    print(ft, "sample", rows[0] if rows else None)
    ucc = "202601769120"
    for row in rows:
        if row.get("Ucc1FilingNumber") == ucc:
            print(ft, "for", ucc, row)
            break
