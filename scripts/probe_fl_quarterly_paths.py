"""Find FL quarterly corporate file paths."""
import requests

AUTH = ("Public", "PubAccess1845!")
paths = [
    "Public/doc/Quarterly/Cor/cor5.txt",
    "Public/doc/quarterly/cor/cor5.txt",
    "Public/doc/Quarterly/Cor/Cor5.txt",
    "Public/doc/Quarterly/Cor/cord5.txt",
    "Public/doc/Quarterly/Cor/cor05.txt",
]
for path in paths:
    url = f"https://sftp.floridados.gov/{path}"
    try:
        r = requests.head(url, auth=AUTH, timeout=15)
        print(r.status_code, path, r.headers.get("Content-Length", ""))
    except Exception as exc:
        print("ERR", path, exc)
