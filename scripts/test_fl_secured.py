"""Test Florida UCC secured-party search option types."""
import json
import requests

BASE = "https://publicsearchapi.floridaucc.com"
session = requests.Session()
session.headers["User-Agent"] = "BusinessLoanLeads/1.0"

types = [
    "OrganizationSecuredPartyName",
    "SecuredPartyName",
    "OrganizationSecuredName",
    "SecuredParty",
    "IndividualSecuredPartyName",
]

for st in types:
    params = {
        "text": "CREDIBLY",
        "searchOptionType": st,
        "searchOptionSubOption": "FiledCompactDebtorNameList",
        "searchCategory": "Standard",
        "rowNumber": 0,
    }
    r = session.get(f"{BASE}/Search", params=params, timeout=30)
    payload = r.json().get("payload") if r.ok else {}
    debtors = (payload or {}).get("debtors") or []
    print(st, r.status_code, "debtors", len(debtors))
    if debtors:
        print("  sample", debtors[0].get("name"), debtors[0].get("uccNumber"))
