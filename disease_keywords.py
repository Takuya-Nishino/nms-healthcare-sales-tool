"""Japanese/English disease keyword mapping for PubMed query construction.

The dictionaries in this module are public, generic clinical terms only. They do
not contain patient-level, hospital-internal, or private information.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DiseaseKeywordSet:
    """Disease-area mapping used to translate user input into PubMed terms."""

    category: str
    japanese_terms: tuple[str, ...]
    english_terms: tuple[str, ...]

    def all_match_terms(self) -> tuple[str, ...]:
        """Return all strings that can identify this disease area."""

        return (self.category, *self.japanese_terms, *self.english_terms)


DISEASE_KEYWORDS: tuple[DiseaseKeywordSet, ...] = (
    DiseaseKeywordSet(
        category="Malignant tumors",
        japanese_terms=("悪性腫瘍", "がん", "癌", "腫瘍", "消化器癌", "胃癌", "大腸癌", "肺癌", "乳癌", "肝癌", "膵癌"),
        english_terms=(
            "cancer",
            "carcinoma",
            "malignant tumor",
            "malignancy",
            "neoplasm",
            "gastric cancer",
            "colorectal cancer",
            "colon cancer",
            "rectal cancer",
            "lung cancer",
            "breast cancer",
            "liver cancer",
            "hepatocellular carcinoma",
            "pancreatic cancer",
            "gastrointestinal cancer",
        ),
    ),
    DiseaseKeywordSet(
        category="Cerebrovascular disease",
        japanese_terms=("脳血管疾患", "脳卒中", "脳梗塞", "脳出血", "くも膜下出血", "一過性脳虚血発作", "TIA"),
        english_terms=(
            "cerebrovascular disease",
            "stroke",
            "ischemic stroke",
            "cerebral infarction",
            "brain infarction",
            "intracerebral hemorrhage",
            "cerebral hemorrhage",
            "subarachnoid hemorrhage",
            "transient ischemic attack",
            "TIA",
        ),
    ),
    DiseaseKeywordSet(
        category="Emergency medicine",
        japanese_terms=("救急", "救命救急", "救急医療", "救急外来", "外傷", "蘇生", "急性期"),
        english_terms=(
            "emergency medicine",
            "emergency department",
            "emergency care",
            "emergency medical service",
            "acute care",
            "trauma",
            "resuscitation",
            "critical illness",
            "emergency surgery",
        ),
    ),
    DiseaseKeywordSet(
        category="Critical care",
        japanese_terms=("集中治療", "重症患者", "重症", "ICU", "敗血症", "ショック", "人工呼吸", "多臓器不全"),
        english_terms=(
            "critical care",
            "critically ill",
            "critical illness",
            "intensive care",
            "ICU",
            "sepsis",
            "septic shock",
            "shock",
            "mechanical ventilation",
            "respiratory failure",
            "multiple organ failure",
            "organ dysfunction",
        ),
    ),
    DiseaseKeywordSet(
        category="Intensive care",
        japanese_terms=("集中治療", "ICU", "集中治療室", "人工呼吸管理", "ICU入室", "ICU退室"),
        english_terms=(
            "intensive care",
            "intensive care unit",
            "ICU",
            "mechanical ventilation",
            "ventilated patients",
            "ICU admission",
            "ICU discharge",
            "intensive care medicine",
        ),
    ),
    DiseaseKeywordSet(
        category="Perioperative medicine",
        japanese_terms=("周術期", "手術", "麻酔", "術後合併症", "術後せん妄", "術後死亡", "術前リスク", "術中管理"),
        english_terms=(
            "perioperative medicine",
            "surgery",
            "anesthesia",
            "anaesthesia",
            "postoperative complication",
            "postoperative complications",
            "postoperative delirium",
            "postoperative mortality",
            "preoperative risk",
            "intraoperative management",
            "surgical outcomes",
        ),
    ),
)


def list_categories() -> list[str]:
    """Return configured disease categories for UI dropdowns."""

    return [item.category for item in DISEASE_KEYWORDS]


def get_keyword_set(category: str) -> DiseaseKeywordSet:
    """Return a configured keyword set by category name."""

    for item in DISEASE_KEYWORDS:
        if item.category == category:
            return item
    raise ValueError(f"Unknown disease category: {category}")


def map_disease_keyword(user_input: str, preferred_category: str | None = None) -> DiseaseKeywordSet:
    """Map Japanese/English user input to a disease keyword set.

    A selected category takes priority. Without a selected category, exact and
    partial case-insensitive matching are used. Unknown input becomes a safe
    custom English PubMed free-text term.
    """

    if preferred_category:
        return get_keyword_set(preferred_category)

    cleaned = user_input.strip()
    if not cleaned:
        raise ValueError("Disease keyword input is required.")

    folded = cleaned.casefold()
    for item in DISEASE_KEYWORDS:
        for term in item.all_match_terms():
            term_folded = term.casefold()
            if folded == term_folded or folded in term_folded or term_folded in folded:
                return item

    return DiseaseKeywordSet(category="Custom", japanese_terms=(), english_terms=(cleaned,))


def build_disease_query_terms(user_input: str, preferred_category: str | None = None) -> tuple[str, list[str]]:
    """Return the mapped disease category and English PubMed terms."""

    keyword_set = map_disease_keyword(user_input, preferred_category)
    return keyword_set.category, list(keyword_set.english_terms)
