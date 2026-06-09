"""Verify that the local checkout contains runnable implementation files."""

from __future__ import annotations

from pathlib import Path

REQUIRED_SOURCE_FILES = (
    "app.py",
    "disease_keywords.py",
    "normalize_departments.py",
    "pubmed_search.py",
    "scoring.py",
)


def _line_count(path: Path) -> int:
    return len(path.read_text(encoding="utf-8").splitlines())


def main() -> None:
    print("Checking source files...")
    for filename in REQUIRED_SOURCE_FILES:
        path = Path(filename)
        if not path.exists():
            raise FileNotFoundError(f"Missing required source file: {filename}")
        lines = _line_count(path)
        if lines < 10:
            raise RuntimeError(f"Source file looks empty or incomplete: {filename} ({lines} lines)")
        print(f"  OK {filename}: {lines} lines")

    print("\nChecking imports and dry-run behavior...")
    from disease_keywords import build_disease_query_terms
    from normalize_departments import normalize_department
    from pubmed_search import build_query_components
    from scoring import calculate_score

    category, terms = build_disease_query_terms("悪性腫瘍")
    assert category == "Malignant tumors" and "cancer" in terms

    department = normalize_department("Department of Emergency and Critical Care Medicine, Nippon Medical School")
    assert department == "Emergency and Critical Care"

    score, details = calculate_score(
        first_author_nms_flag=True,
        nms_affiliation_flag=True,
        publication_year=2026,
        disease_area=category,
        normalized_department=department,
        current_year=2026,
    )
    assert score == 8 and "first_author_nms +3" in details

    mapped_area, components = build_query_components("悪性腫瘍", start_year=2021, end_year=2026)
    assert mapped_area == "Malignant tumors" and "Nippon Medical School" in components.final_query

    print(f"  OK disease area: {mapped_area}")
    print(f"  OK department: {department}")
    print(f"  OK score: {score} ({details})")
    print(f"  OK query: {components.final_query}")
    print("\nVerification passed. The prototype files are present and runnable.")


if __name__ == "__main__":
    main()
