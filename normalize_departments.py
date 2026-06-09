"""Rule-based department normalization for public PubMed affiliation strings."""

from __future__ import annotations

from dataclasses import dataclass

UNKNOWN_DEPARTMENT = "Unknown"


@dataclass(frozen=True, slots=True)
class DepartmentRule:
    """Map keyword fragments to a normalized department label."""

    normalized_name: str
    keywords: tuple[str, ...]


# Order matters: specific multi-word departments come before broad terms.
DEPARTMENT_RULES: tuple[DepartmentRule, ...] = (
    DepartmentRule("Emergency and Critical Care", ("emergency and critical care", "emergency & critical care")),
    DepartmentRule("Emergency Medicine", ("emergency medicine", "emergency department", "emergency care")),
    DepartmentRule("Critical Care", ("critical care medicine", "critical care")),
    DepartmentRule("Intensive Care", ("intensive care medicine", "intensive care unit", "intensive care", "icu")),
    DepartmentRule("Anesthesiology", ("anesthesiology", "anaesthesiology", "anesthesia", "anaesthesia", "pain medicine")),
    DepartmentRule("Neurosurgery", ("neurosurgery", "neurological surgery")),
    DepartmentRule("Neurology", ("neurology", "neurological medicine")),
    DepartmentRule("Stroke Medicine", ("stroke medicine", "stroke center", "cerebrovascular")),
    DepartmentRule("Gastrointestinal Surgery", ("gastrointestinal surgery", "digestive surgery", "gastroenterological surgery")),
    DepartmentRule("Respiratory Medicine", ("respiratory medicine", "pulmonary medicine", "respiratory care")),
    DepartmentRule("Gastroenterology", ("gastroenterology", "gastrointestinal medicine", "digestive diseases")),
    DepartmentRule("Oncology", ("oncology", "clinical oncology", "medical oncology", "cancer center")),
    DepartmentRule("Hematology", ("hematology", "haematology")),
    DepartmentRule("Radiology", ("radiology", "diagnostic imaging")),
    DepartmentRule("Pathology", ("pathology", "diagnostic pathology")),
    DepartmentRule("Medical Informatics", ("medical informatics", "biomedical informatics")),
    DepartmentRule("Health Policy and Management", ("health policy and management", "health policy", "health management")),
    DepartmentRule("Surgery", ("department of surgery", "surgery")),
)


def normalize_department(affiliation_text: str | None) -> str:
    """Normalize public affiliation text to a configured department label."""

    if not affiliation_text:
        return UNKNOWN_DEPARTMENT

    normalized_text = " ".join(affiliation_text.casefold().split())
    for rule in DEPARTMENT_RULES:
        if any(keyword.casefold() in normalized_text for keyword in rule.keywords):
            return rule.normalized_name
    return UNKNOWN_DEPARTMENT


def is_department_normalized(normalized_department: str | None) -> bool:
    """Return whether normalization found a non-unknown department."""

    return bool(normalized_department and normalized_department != UNKNOWN_DEPARTMENT)
