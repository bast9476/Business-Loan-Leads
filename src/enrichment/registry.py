"""Shared business registry matching helpers."""

from __future__ import annotations

from src.models import Lead, normalize_business_name


def score_business_name_match(debtor_name: str, candidate_name: str) -> float:
    debtor_norm = normalize_business_name(debtor_name)
    candidate_norm = normalize_business_name(candidate_name)
    if not debtor_norm or not candidate_norm:
        return 0.0
    if debtor_norm == candidate_norm:
        return 1.0
    if debtor_norm in candidate_norm or candidate_norm in debtor_norm:
        return 0.85
    debtor_tokens = set(debtor_norm.split())
    candidate_tokens = set(candidate_norm.split())
    if not debtor_tokens:
        return 0.0
    return len(debtor_tokens & candidate_tokens) / len(debtor_tokens)


score_business_match = score_business_name_match


def enrich_from_registry_match(
    lead: Lead,
    candidate: dict,
    *,
    email_fields: tuple[str, ...],
    address_fields: tuple[str, str, str, str],
) -> Lead:
    for field in email_fields:
        email = (candidate.get(field) or "").strip()
        if email and not lead.email:
            lead.email = email
            break

    addr_key, city_key, state_key, zip_key = address_fields
    if not lead.address:
        lead.address = (candidate.get(addr_key) or "").strip()
    if not lead.city:
        lead.city = (candidate.get(city_key) or "").strip()
    if not lead.state:
        lead.state = (candidate.get(state_key) or "").strip()
    if not lead.zip_code:
        lead.zip_code = (candidate.get(zip_key) or "").strip()
    return lead
