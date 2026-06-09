"""Transparent rule-based research activity scoring."""

from __future__ import annotations

from datetime import date
from typing import Any

from normalize_departments import is_department_normalized


def _as_bool(value: Any) -> bool:
    if isinstance(value, str):
        return value.strip().casefold() in {"1", "true", "yes", "y"}
    return bool(value)


def is_recent_publication(year: int | str | None, current_year: int | None = None, window_years: int = 5) -> bool:
    """Return True if the publication year is within the recent window."""

    if current_year is None:
        current_year = date.today().year
    try:
        publication_year = int(year) if year not in (None, "") else None
    except (TypeError, ValueError):
        return False
    return publication_year is not None and current_year - window_years < publication_year <= current_year


def calculate_score(
    *,
    first_author_nms_flag: bool = False,
    last_author_nms_flag: bool = False,
    nms_affiliation_flag: bool = False,
    publication_year: int | str | None = None,
    disease_area: str | None = None,
    normalized_department: str | None = None,
    current_year: int | None = None,
) -> tuple[int, str]:
    """Calculate total score and human-readable score details."""

    score = 0
    details: list[str] = []

    if _as_bool(first_author_nms_flag):
        score += 3
        details.append("first_author_nms +3")
    if _as_bool(last_author_nms_flag):
        score += 3
        details.append("last_author_nms +3")
    if _as_bool(nms_affiliation_flag):
        score += 2
        details.append("nms_affiliation +2")
    if is_recent_publication(publication_year, current_year=current_year):
        score += 1
        details.append("recent_publication +1")
    if disease_area:
        score += 1
        details.append("disease_area_matched +1")
    if is_department_normalized(normalized_department):
        score += 1
        details.append("department_normalized +1")

    return score, "; ".join(details) if details else "no scoring criteria met"
