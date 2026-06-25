"""Dump NY UCC 404 response for debugging."""
import requests

session = requests.Session()
session.headers["User-Agent"] = "Mozilla/5.0"
url = "https://appext20.dos.ny.gov/pls/ucc_public/web_search.menu_frame"
r = session.get(url, timeout=25)
print(r.status_code)
print(r.text[:2500])
