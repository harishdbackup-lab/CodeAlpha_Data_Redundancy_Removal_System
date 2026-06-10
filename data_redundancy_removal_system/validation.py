from __future__ import annotations

import re


EMAIL_RE = re.compile(r"^[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}$", re.IGNORECASE)


def normalize_spaces(value: str) -> str:
    return " ".join((value or "").strip().split())


def normalize_name(value: str) -> str:
    return normalize_spaces(value).casefold()


def normalize_email(value: str) -> str:
    return normalize_spaces(value).casefold()


def normalize_phone(value: str) -> str:
    return "".join(ch for ch in value or "" if ch.isdigit())


def normalize_address(value: str) -> str:
    compact = normalize_spaces(value).casefold()
    replacements = {
        " street": " st",
        " avenue": " ave",
        " road": " rd",
        " boulevard": " blvd",
    }
    for old, new in replacements.items():
        compact = compact.replace(old, new)
    return compact


def normalize_record(record: dict) -> dict:
    return {
        "full_name": normalize_spaces(record.get("full_name", "")),
        "email": normalize_email(record.get("email", "")),
        "phone": normalize_spaces(record.get("phone", "")),
        "address": normalize_spaces(record.get("address", "")),
        "normalized_name": normalize_name(record.get("full_name", "")),
        "normalized_email": normalize_email(record.get("email", "")),
        "normalized_phone": normalize_phone(record.get("phone", "")),
        "normalized_address": normalize_address(record.get("address", "")),
    }


def validate_record(record: dict) -> tuple[bool, list[str], dict]:
    normalized = normalize_record(record)
    errors: list[str] = []

    if len(normalized["full_name"]) < 2:
        errors.append("full_name must contain at least 2 characters")

    if not EMAIL_RE.match(normalized["email"]):
        errors.append("email must be valid")

    if not (7 <= len(normalized["normalized_phone"]) <= 15):
        errors.append("phone must contain 7 to 15 digits")

    if len(normalized["address"]) < 5:
        errors.append("address must contain at least 5 characters")

    return not errors, errors, normalized
