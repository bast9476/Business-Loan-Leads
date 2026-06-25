"""Convert raw UCC records into Lead objects."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from src.models import Lead, parse_iso_date


def ucc_record_to_lead_ct(record: dict, lender_name: str) -> Lead:
    business = (record.get("debtor_nm_bus") or "").strip()
    if not business:
        first = (record.get("debtor_nm_first") or "").strip()
        last = (record.get("debtor_nm_last") or "").strip()
        business = " ".join(p for p in (first, last) if p)

    return Lead(
        business_name=business,
        contact_name=_person_name(record, "debtor_nm_first", "debtor_nm_last")
        if not record.get("debtor_nm_bus")
        else "",
        address=(record.get("debtor_ad_str1") or "").strip(),
        city=(record.get("debtor_ad_city") or "").strip(),
        state=(record.get("debtor_ad_state") or "").strip(),
        zip_code=(record.get("debtor_ad_zip") or "").strip(),
        lender=lender_name,
        secured_party=(record.get("sec_party_nm_bus") or "").strip()
        or _person_name(record, "sec_party_nm_first", "sec_party_nm_last"),
        filing_number=(record.get("id_ucc_flng_nbr") or record.get("id_lien_flng_nbr") or "").strip(),
        filing_date=parse_iso_date(record.get("dt_accept")),
        source_state="CT",
        source="ucc_filing",
        extra={
            "lien_status": record.get("lien_status") or "",
            "filing_type": record.get("cd_flng_type") or "",
        },
    )


def ucc_record_to_lead_fl(
    *,
    debtor: dict[str, str],
    secured: dict[str, str],
    filing: dict[str, str],
    lender_name: str,
) -> Lead:
    filing_date = _parse_fl_date(filing.get("FilingDate") or "")
    return Lead(
        business_name=(debtor.get("DebName") or "").strip(),
        address=(debtor.get("DebAddressLine1") or "").strip(),
        city=(debtor.get("DebCity") or "").strip(),
        state=(debtor.get("DebState") or "").strip(),
        zip_code=(debtor.get("DebZipCode") or "").strip(),
        lender=lender_name,
        secured_party=(secured.get("SecName") or "").strip(),
        filing_number=(filing.get("Ucc1FilingNumber") or debtor.get("Ucc1FilingNumber") or "").strip(),
        filing_date=filing_date,
        source_state="FL",
        source="ucc_filing",
        extra={
            "lien_status": filing.get("FilingStatus") or debtor.get("DebFilingStatus") or "",
        },
    )


def ucc_record_to_lead_co(
    *,
    debtor: dict[str, Any],
    secured: dict[str, Any],
    filing: dict[str, Any] | None,
    lender_name: str,
) -> Lead:
    business = (debtor.get("organizationname") or "").strip()
    if not business:
        first = (debtor.get("firstname") or "").strip()
        last = (debtor.get("lastname") or "").strip()
        business = " ".join(p for p in (first, last) if p)

    filing_date = ""
    if filing:
        filing_date = parse_iso_date(filing.get("filingdate"))

    return Lead(
        business_name=business,
        address=(debtor.get("address1") or "").strip(),
        city=(debtor.get("city") or "").strip(),
        state=(debtor.get("state") or "CO").strip(),
        zip_code=(debtor.get("zipcode") or "").strip(),
        lender=lender_name,
        secured_party=(secured.get("organizationname") or "").strip(),
        filing_number=(str(filing.get("transactionid") or "") if filing else secured.get("fileid") or "").strip(),
        filing_date=filing_date,
        source_state="CO",
        source="ucc_filing",
        extra={"file_id": secured.get("fileid") or ""},
    )


def ucc_record_to_lead_ny(record: dict[str, Any], lender_name: str, secured_party: str) -> Lead:
    address = (record.get("debtor_address") or "").strip()
    city = state = zip_code = ""
    if "," in address:
        parts = [p.strip() for p in address.split(",")]
        if len(parts) >= 2:
            city = parts[0]
            tail = parts[1].split()
            if tail:
                state = tail[0]
            if len(tail) >= 2:
                zip_code = tail[1]

    return Lead(
        business_name=(record.get("debtor_name") or "").strip(),
        address=address,
        city=city,
        state=state or "NY",
        zip_code=zip_code,
        lender=lender_name,
        secured_party=secured_party,
        filing_number=(record.get("lien_number") or "").strip(),
        filing_date=(record.get("filing_date") or "").strip(),
        source_state="NY",
        source="ucc_filing",
        extra={"lien_status": record.get("lien_status") or ""},
    )


def _person_name(record: dict, first_key: str, last_key: str) -> str:
    return " ".join(
        p
        for p in (
            (record.get(first_key) or "").strip(),
            (record.get(last_key) or "").strip(),
        )
        if p
    )


def _parse_fl_date(value: str) -> str:
    value = (value or "").strip()
    if not value:
        return ""
    for fmt in ("%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(value, fmt).date().isoformat()
        except ValueError:
            continue
    return value
