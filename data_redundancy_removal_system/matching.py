from __future__ import annotations

from difflib import SequenceMatcher


NEAR_DUPLICATE_THRESHOLD = 0.82


def ratio(left: str, right: str) -> float:
    if not left and not right:
        return 1.0
    if not left or not right:
        return 0.0
    return SequenceMatcher(None, left, right).ratio()


def weighted_similarity(candidate: dict, existing: dict) -> float:
    name_score = ratio(candidate["normalized_name"], existing["normalized_name"])
    email_score = ratio(candidate["normalized_email"], existing["normalized_email"])
    phone_score = ratio(candidate["normalized_phone"], existing["normalized_phone"])
    address_score = ratio(candidate["normalized_address"], existing["normalized_address"])

    return round(
        (name_score * 0.35)
        + (email_score * 0.20)
        + (phone_score * 0.20)
        + (address_score * 0.25),
        4,
    )


def is_exact_duplicate(candidate: dict, existing: dict) -> bool:
    same_email = candidate["normalized_email"] == existing["normalized_email"]
    same_identity = (
        candidate["normalized_name"] == existing["normalized_name"]
        and candidate["normalized_phone"] == existing["normalized_phone"]
    )
    return same_email or same_identity
