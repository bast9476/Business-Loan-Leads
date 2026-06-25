"""Try downloading FL daily corporate file and search for EMPIRECITY."""
import io
import re
from datetime import date, timedelta

import requests

HOST = "https://sftp.floridados.gov"
AUTH = ("Public", "PubAccess1845!")

# Corporate file field positions (1-based in docs -> 0-based slice)
CORP_NAME = slice(12, 12 + 192)
OFFICER1_NAME = slice(676, 676 + 42)  # field 39 per cor.html - verify
DOC_NUM = slice(0, 12)


def slice_field(line: str, spec: slice) -> str:
    return line[spec].strip() if len(line) >= spec.stop else ""


def download_day(day: date) -> list[str]:
    name = f"{day.strftime('%Y%m%d')}c.txt"
    url = f"{HOST}/Public/doc/cor/{name}"
    r = requests.get(url, auth=AUTH, timeout=120)
    print(day, name, "status", r.status_code, "bytes", len(r.content))
    if not r.ok:
        return []
    return r.text.splitlines()


def search_lines(lines: list[str], needle: str) -> list[str]:
    hits = []
    n = needle.upper()
    for line in lines:
        corp = slice_field(line, CORP_NAME).upper()
        if n in corp:
            hits.append(line)
    return hits


if __name__ == "__main__":
    for offset in range(0, 14):
        day = date(2026, 6, 17) - timedelta(days=offset)
        lines = download_day(day)
        if not lines:
            continue
        print(" sample corp:", slice_field(lines[0], CORP_NAME)[:60])
        for needle in ("EMPIRECITY", "J. D. PARTNERS", "EMPIRE CITY"):
            hits = search_lines(lines, needle.replace(".", "").replace(" ", ""))
            if hits:
                print(" ", needle, "hits", len(hits), "->", slice_field(hits[0], CORP_NAME))
