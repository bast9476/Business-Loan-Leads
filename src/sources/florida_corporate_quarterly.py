"""Search Florida quarterly corporate snapshot for existing entities."""

from __future__ import annotations

import logging
from pathlib import Path

import requests

from src.enrichment.registry import score_business_name_match
from src.models import normalize_business_name
from src.sources.florida_corporate import RECORD_LEN, _parse_record

logger = logging.getLogger(__name__)

SFTP_BASE = "https://sftp.floridados.gov/Public/doc/Quarterly/Cor"
SFTP_AUTH = ("Public", "PubAccess1845!")
CACHE_DIR = Path(__file__).resolve().parents[2] / "data" / "fl_corporate"


class FloridaQuarterlyCorporateClient:
    """Name search over FL quarterly cor0–cor9.txt (full active entity snapshot)."""

    def __init__(self, timeout: int = 300) -> None:
        self.timeout = timeout
        self.session = requests.Session()
        self.session.auth = SFTP_AUTH
        CACHE_DIR.mkdir(parents=True, exist_ok=True)

    def _file_url(self, digit: int) -> str:
        return f"{SFTP_BASE}/cor{digit}.txt"

    def _cache_path(self, digit: int) -> Path:
        return CACHE_DIR / f"cor{digit}.txt"

    def _download_url(self, digit: int) -> str | None:
        for path in (
            f"Public/doc/Quarterly/Cor/cor{digit}.txt",
            f"Public/doc/quarterly/cor/cor{digit}.txt",
            f"Public/doc/Quarterly/Cor/Cor{digit}.txt",
        ):
            url = f"https://sftp.floridados.gov/{path}"
            try:
                response = self.session.head(url, timeout=30)
                if response.ok:
                    return url
            except requests.RequestException:
                continue
        return None

    def _ensure_cached(self, digit: int) -> Path | None:
        path = self._cache_path(digit)
        if path.exists() and path.stat().st_size > 1000:
            return path
        url = self._download_url(digit)
        if not url:
            logger.debug("FL quarterly cor%d.txt not found on state SFTP", digit)
            return None
        logger.info("Downloading FL quarterly corporate index cor%d.txt (cached locally)", digit)
        try:
            response = self.session.get(url, timeout=self.timeout)
            if not response.ok:
                return None
            path.write_bytes(response.content)
            return path
        except requests.RequestException as exc:
            logger.warning("FL quarterly download failed for cor%d: %s", digit, exc)
            return None

    def search_by_name(self, business_name: str) -> dict[str, str] | None:
        if not business_name:
            return None
        best: dict[str, str] | None = None
        best_score = 0.0
        for digit in range(10):
            path = self._ensure_cached(digit)
            if not path:
                continue
            match = self._search_file(path, business_name)
            if match:
                score = match.get("_score", 0.0)
                if score > best_score:
                    best_score = score
                    best = match
            if best_score >= 1.0:
                break
        if best:
            best.pop("_score", None)
        return best

    def _search_file(self, path: Path, business_name: str) -> dict[str, str] | None:
        best: dict[str, str] | None = None
        best_score = 0.0
        with path.open(encoding="latin-1", errors="replace") as handle:
            for line in handle:
                if len(line) < RECORD_LEN:
                    continue
                record = _parse_record(line)
                score = score_business_name_match(business_name, record.get("name") or "")
                if score > best_score:
                    best_score = score
                    best = {**record, "_score": score}
                if best_score >= 1.0:
                    break
        if best_score < 0.85:
            return None
        return best

    def search_by_token(self, token: str) -> dict[str, str] | None:
        token_norm = normalize_business_name(token)
        if not token_norm or len(token_norm) < 4:
            return None
        for digit in range(10):
            path = self._ensure_cached(digit)
            if not path:
                continue
            with path.open(encoding="latin-1", errors="replace") as handle:
                for line in handle:
                    if len(line) < RECORD_LEN:
                        continue
                    record = _parse_record(line)
                    name_norm = normalize_business_name(record.get("name") or "")
                    if token_norm in name_norm:
                        return record
        return None
