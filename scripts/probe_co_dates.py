from datetime import date, timedelta

import requests

cutoff = (date.today() - timedelta(days=7)).isoformat()
r = requests.get(
    "https://data.colorado.gov/resource/wffy-3uut.json",
    params={"$where": f"filingdate >= '{cutoff}'", "$limit": 5000, "$order": "filingdate DESC"},
    timeout=60,
)
filings = r.json()
file_ids = {str(f.get("fileid")) for f in filings if f.get("fileid")}
print("cutoff", cutoff, "filings", len(filings), "unique fileids", len(file_ids))

r2 = requests.get(
    "https://data.colorado.gov/resource/ap62-sav4.json",
    params={"$where": "contains(upper(organizationname),'CREDIBLY')", "$limit": 5000},
    timeout=60,
)
secured = r2.json()
recent = [s for s in secured if str(s.get("fileid")) in file_ids]
print("credibly secured total", len(secured), "in 7d window", len(recent))
