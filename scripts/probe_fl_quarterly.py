"""Inspect FL quarterly cordata.zip structure."""
import io
import zipfile

import requests

AUTH = ("Public", "PubAccess1845!")
URL = "https://sftp.floridados.gov/Public/doc/Quarterly/Cor/cordata.zip"

print("Downloading first 5MB to inspect zip central directory...")
r = requests.get(URL, auth=AUTH, stream=True, timeout=120)
r.raise_for_status()

buf = io.BytesIO()
for chunk in r.iter_content(1024 * 1024):
    buf.write(chunk)
    if buf.tell() > 5_000_000:
        break
buf.seek(0)
try:
    zf = zipfile.ZipFile(buf)
    print("files:", zf.namelist()[:20], "count", len(zf.namelist()))
except zipfile.BadZipFile as exc:
    print("partial zip error:", exc)
