"""PubMed query building, retrieval, parsing, scoring, and export utilities."""

from __future__ import annotations

import argparse
import re
import time
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import pandas as pd
import requests

from disease_keywords import build_disease_query_terms
from normalize_departments import normalize_department
from scoring import calculate_score
from summarize_results import export_notebooklm_bundle

NCBI_EUTILS_BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
PUBMED_DATABASE = "pubmed"
DEFAULT_RETMAX = 50
REQUEST_TIMEOUT_SECONDS = 30

INSTITUTION_AFFILIATION_TERMS: tuple[str, ...] = (
    "Nippon Medical School",
    "Nippon Medical School Hospital",
    "Nippon Medical School Chiba Hokusoh Hospital",
    "Nippon Medical School Musashi Kosugi Hospital",
    "Nippon Medical School Tama Nagayama Hospital",
    "NMS Hospital",
    "NMS Chiba Hokusoh Hospital",
    "NMS Musashi Kosugi Hospital",
    "NMS Tama Nagayama Hospital",
)

OUTPUT_COLUMNS = [
    "PMID",
    "Title",
    "Year",
    "Journal",
    "Abstract",
    "DOI",
    "PubMed URL",
    "Authors",
    "First author",
    "Last author",
    "first_author",
    "last_author",
    "first_author_nms_flag",
    "last_author_nms_flag",
    "nms_affiliation_flag",
    "Affiliation",
    "Disease area",
    "Search keyword",
    "PubMed query",
    "Normalized department",
    "Score",
    "Score details",
]


@dataclass(frozen=True, slots=True)
class QueryComponents:
    """Inspectable PubMed query parts."""

    disease_query: str
    institution_query: str
    year_range_query: str | None = None
    department_query: str | None = None

    @property
    def final_query(self) -> str:
        parts = [self.institution_query, self.disease_query]
        if self.year_range_query:
            parts.append(self.year_range_query)
        if self.department_query:
            parts.append(self.department_query)
        return " AND ".join(f"({part})" for part in parts)


def _quote_term(term: str, field: str | None = None) -> str:
    quoted = f'"{term.strip().replace(chr(34), "")}"'
    return f"{quoted}[{field}]" if field else quoted


def build_or_query(terms: list[str] | tuple[str, ...], field: str | None = None) -> str:
    """Build an OR query from non-empty terms."""

    cleaned = [term.strip() for term in terms if term and term.strip()]
    if not cleaned:
        raise ValueError("At least one query term is required.")
    return " OR ".join(_quote_term(term, field=field) for term in cleaned)


def build_year_range_query(start_year: int | None = None, end_year: int | None = None) -> str | None:
    """Build optional PubMed Date - Publication range syntax."""

    if start_year is None and end_year is None:
        return None
    start = start_year or 1800
    end = end_year or date.today().year
    if start > end:
        raise ValueError("Start year must be less than or equal to end year.")
    return f'"{start}"[Date - Publication] : "{end}"[Date - Publication]'


def build_query_components(
    search_keyword: str,
    disease_category: str | None = None,
    start_year: int | None = None,
    end_year: int | None = None,
    department_terms: list[str] | None = None,
) -> tuple[str, QueryComponents]:
    """Map user input and return disease area plus inspectable query parts."""

    disease_area, disease_terms = build_disease_query_terms(search_keyword, disease_category)
    return disease_area, QueryComponents(
        disease_query=build_or_query(disease_terms),
        institution_query=build_or_query(INSTITUTION_AFFILIATION_TERMS, field="Affiliation"),
        year_range_query=build_year_range_query(start_year, end_year),
        department_query=build_or_query(department_terms, field="Affiliation") if department_terms else None,
    )


def affiliation_contains_nms(affiliation_text: str | None) -> bool:
    """Return True when text includes a configured NMS affiliation term."""

    if not affiliation_text:
        return False
    folded = affiliation_text.casefold()
    return any(term.casefold() in folded for term in INSTITUTION_AFFILIATION_TERMS)


def _request_eutils(endpoint: str, params: dict[str, Any]) -> requests.Response:
    response = requests.get(f"{NCBI_EUTILS_BASE_URL}/{endpoint}", params=params, timeout=REQUEST_TIMEOUT_SECONDS)
    response.raise_for_status()
    return response


def search_pmids_page(
    query: str,
    retmax: int = DEFAULT_RETMAX,
    retstart: int = 0,
    email: str | None = None,
    tool: str = "nms-healthcare-sales-tool",
) -> tuple[list[str], int]:
    """Search PubMed with ESearch and return one PMID page plus total count."""

    if retmax < 1:
        raise ValueError("retmax must be at least 1.")
    if retstart < 0:
        raise ValueError("retstart must be non-negative.")
    params: dict[str, Any] = {
        "db": PUBMED_DATABASE,
        "term": query,
        "retmode": "json",
        "retmax": retmax,
        "retstart": retstart,
        "sort": "pub+date",
        "tool": tool,
    }
    if email:
        params["email"] = email
    payload = _request_eutils("esearch.fcgi", params).json()
    result = payload.get("esearchresult", {})
    return result.get("idlist", []), int(result.get("count", 0))


def search_pmids(query: str, retmax: int = DEFAULT_RETMAX, email: str | None = None, tool: str = "nms-healthcare-sales-tool") -> list[str]:
    """Search PubMed with ESearch and return PMIDs."""

    pmids, _ = search_pmids_page(query, retmax=retmax, email=email, tool=tool)
    return pmids


def search_all_pmids(
    query: str,
    max_records: int = 1000,
    page_size: int = 100,
    email: str | None = None,
    tool: str = "nms-healthcare-sales-tool",
    request_delay_seconds: float = 0.34,
) -> tuple[list[str], int]:
    """Page through ESearch results and return up to ``max_records`` PMIDs."""

    if max_records < 1:
        raise ValueError("max_records must be at least 1.")
    if page_size < 1:
        raise ValueError("page_size must be at least 1.")

    all_pmids: list[str] = []
    total_count = 0
    for retstart in range(0, max_records, page_size):
        retmax = min(page_size, max_records - retstart)
        pmids, total_count = search_pmids_page(
            query,
            retmax=retmax,
            retstart=retstart,
            email=email,
            tool=tool,
        )
        all_pmids.extend(pmids)
        if len(all_pmids) >= min(total_count, max_records) or not pmids:
            break
        if request_delay_seconds > 0:
            time.sleep(request_delay_seconds)
    return all_pmids, total_count


def fetch_pubmed_xml(pmids: list[str], email: str | None = None, tool: str = "nms-healthcare-sales-tool") -> str:
    """Fetch article XML with EFetch."""

    if not pmids:
        return ""
    params: dict[str, Any] = {"db": PUBMED_DATABASE, "id": ",".join(pmids), "retmode": "xml", "tool": tool}
    if email:
        params["email"] = email
    return _request_eutils("efetch.fcgi", params).text


def _text(element: ET.Element | None) -> str:
    return element.text.strip() if element is not None and element.text else ""


def _element_text(element: ET.Element | None) -> str:
    return "".join(element.itertext()).strip() if element is not None else ""


def _abstract_text(article: ET.Element) -> str:
    parts = [_element_text(element) for element in article.findall(".//Abstract/AbstractText")]
    return "\n".join(part for part in parts if part)


def _doi(article: ET.Element) -> str:
    for article_id in article.findall(".//ArticleId"):
        if article_id.attrib.get("IdType") == "doi":
            return _element_text(article_id)
    for elocation in article.findall(".//ELocationID"):
        if elocation.attrib.get("EIdType") == "doi":
            return _element_text(elocation)
    return ""


def _publication_year(article: ET.Element) -> str:
    paths = (
        ".//JournalIssue/PubDate/Year",
        ".//ArticleDate/Year",
        ".//PubMedPubDate[@PubStatus='pubmed']/Year",
    )
    for path in paths:
        year = _text(article.find(path))
        if year:
            return year
    match = re.search(r"(18|19|20)\d{2}", _text(article.find(".//JournalIssue/PubDate/MedlineDate")))
    return match.group(0) if match else ""


def _format_author(author: ET.Element) -> str:
    collective = _text(author.find("CollectiveName"))
    if collective:
        return collective
    last = _text(author.find("LastName"))
    fore = _text(author.find("ForeName"))
    initials = _text(author.find("Initials"))
    if last and fore:
        return f"{fore} {last}"
    if last and initials:
        return f"{initials} {last}"
    return last or fore or initials


def _author_affiliations(author: ET.Element) -> list[str]:
    affiliations: list[str] = []
    for affiliation in author.findall(".//Affiliation"):
        text = _element_text(affiliation)
        if text:
            affiliations.append(text)
    return affiliations


def parse_pubmed_xml(xml_text: str, *, disease_area: str, search_keyword: str, pubmed_query: str) -> pd.DataFrame:
    """Parse PubMed XML into the required pandas DataFrame columns."""

    if not xml_text.strip():
        return pd.DataFrame(columns=OUTPUT_COLUMNS)

    root = ET.fromstring(xml_text)
    rows: list[dict[str, Any]] = []
    for article in root.findall(".//PubmedArticle"):
        authors = article.findall(".//AuthorList/Author")
        author_names = [_format_author(author) for author in authors]
        author_names = [name for name in author_names if name]
        author_affiliations = [_author_affiliations(author) for author in authors]

        all_affiliations: list[str] = []
        for values in author_affiliations:
            all_affiliations.extend(values)
        affiliation_text = "; ".join(dict.fromkeys(all_affiliations))

        first_author = author_names[0] if author_names else ""
        last_author = author_names[-1] if author_names else ""
        first_author_affiliations = author_affiliations[0] if author_affiliations else []
        last_author_affiliations = author_affiliations[-1] if author_affiliations else []
        first_author_nms = any(affiliation_contains_nms(text) for text in first_author_affiliations)
        last_author_nms = any(affiliation_contains_nms(text) for text in last_author_affiliations)
        nms_affiliation = affiliation_contains_nms(affiliation_text)
        normalized_department = normalize_department(affiliation_text)
        year = _publication_year(article)
        score, score_details = calculate_score(
            first_author_nms_flag=first_author_nms,
            last_author_nms_flag=last_author_nms,
            nms_affiliation_flag=nms_affiliation,
            publication_year=year,
            disease_area=disease_area,
            normalized_department=normalized_department,
        )

        rows.append(
            {
                "PMID": _text(article.find(".//PMID")),
                "Title": _element_text(article.find(".//ArticleTitle")),
                "Year": year,
                "Journal": _text(article.find(".//Journal/Title")) or _text(article.find(".//Journal/ISOAbbreviation")),
                "Abstract": _abstract_text(article),
                "DOI": _doi(article),
                "PubMed URL": f"https://pubmed.ncbi.nlm.nih.gov/{_text(article.find('.//PMID'))}/" if _text(article.find(".//PMID")) else "",
                "Authors": "; ".join(author_names),
                "First author": first_author,
                "Last author": last_author,
                "first_author": first_author,
                "last_author": last_author,
                "first_author_nms_flag": first_author_nms,
                "last_author_nms_flag": last_author_nms,
                "nms_affiliation_flag": nms_affiliation,
                "Affiliation": affiliation_text,
                "Disease area": disease_area,
                "Search keyword": search_keyword,
                "PubMed query": pubmed_query,
                "Normalized department": normalized_department,
                "Score": score,
                "Score details": score_details,
            }
        )

    return pd.DataFrame(rows, columns=OUTPUT_COLUMNS)


def search_pubmed(
    search_keyword: str,
    disease_category: str | None = None,
    start_year: int | None = None,
    end_year: int | None = None,
    department_terms: list[str] | None = None,
    retmax: int = DEFAULT_RETMAX,
    email: str | None = None,
    request_delay_seconds: float = 0.34,
) -> tuple[pd.DataFrame, QueryComponents]:
    """Build query, retrieve public PubMed metadata, and parse results."""

    disease_area, components = build_query_components(search_keyword, disease_category, start_year, end_year, department_terms)
    pmids = search_pmids(components.final_query, retmax=retmax, email=email)
    if request_delay_seconds > 0:
        time.sleep(request_delay_seconds)
    xml_text = fetch_pubmed_xml(pmids, email=email)
    return parse_pubmed_xml(xml_text, disease_area=disease_area, search_keyword=search_keyword, pubmed_query=components.final_query), components


def search_pubmed_all(
    search_keyword: str,
    disease_category: str | None = None,
    start_year: int | None = None,
    end_year: int | None = None,
    department_terms: list[str] | None = None,
    max_records: int = 1000,
    page_size: int = 100,
    fetch_batch_size: int = 100,
    email: str | None = None,
    request_delay_seconds: float = 0.34,
) -> tuple[pd.DataFrame, QueryComponents, int]:
    """Retrieve up to ``max_records`` matching PubMed records with pagination."""

    disease_area, components = build_query_components(search_keyword, disease_category, start_year, end_year, department_terms)
    pmids, total_count = search_all_pmids(
        components.final_query,
        max_records=max_records,
        page_size=page_size,
        email=email,
        request_delay_seconds=request_delay_seconds,
    )

    frames: list[pd.DataFrame] = []
    for start in range(0, len(pmids), fetch_batch_size):
        batch_pmids = pmids[start : start + fetch_batch_size]
        xml_text = fetch_pubmed_xml(batch_pmids, email=email)
        frames.append(parse_pubmed_xml(xml_text, disease_area=disease_area, search_keyword=search_keyword, pubmed_query=components.final_query))
        if request_delay_seconds > 0 and start + fetch_batch_size < len(pmids):
            time.sleep(request_delay_seconds)

    if not frames:
        return pd.DataFrame(columns=OUTPUT_COLUMNS), components, total_count
    return pd.concat(frames, ignore_index=True), components, total_count


def _safe_filename(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9]+", "_", value.strip().lower()).strip("_") or "pubmed_results"


def export_results(
    dataframe: pd.DataFrame,
    disease_area: str,
    output_dir: str | Path = "outputs",
    start_year: int | None = None,
    end_year: int | None = None,
) -> dict[str, Path]:
    """Export results to CSV and Excel under the output directory."""

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    suffix = f"_{start_year or 'any'}_{end_year or 'any'}" if start_year or end_year else ""
    base_name = f"{_safe_filename(disease_area)}_pubmed_results_{date.today():%Y%m%d}{suffix}"
    csv_path = output_path / f"{base_name}.csv"
    excel_path = output_path / f"{base_name}.xlsx"
    dataframe.to_csv(csv_path, index=False, encoding="utf-8-sig")
    dataframe.to_excel(excel_path, index=False)
    return {"csv": csv_path, "excel": excel_path}


def _parse_department_terms(raw_terms: str | None) -> list[str] | None:
    if not raw_terms:
        return None
    terms = [term.strip() for term in raw_terms.split(",") if term.strip()]
    return terms or None


def main() -> None:
    """Run a PubMed search from the command line."""

    parser = argparse.ArgumentParser(description="Search public PubMed metadata for NMS research activity.")
    parser.add_argument("--keyword", required=True, help="Japanese or English disease keyword, e.g. 悪性腫瘍")
    parser.add_argument("--category", default=None, help="Optional configured disease category name")
    parser.add_argument("--start-year", type=int, default=None, help="Optional publication start year")
    parser.add_argument("--end-year", type=int, default=None, help="Optional publication end year")
    parser.add_argument("--department-terms", default=None, help="Optional comma-separated affiliation department terms")
    parser.add_argument("--retmax", type=int, default=10, help="Maximum PubMed records to retrieve")
    parser.add_argument("--all", action="store_true", help="Page through all matches up to --max-records")
    parser.add_argument("--max-records", type=int, default=1000, help="Safety cap for --all mode")
    parser.add_argument("--email", default=None, help="Optional email for NCBI E-utilities requests")
    parser.add_argument("--export", action="store_true", help="Export results to CSV and Excel under outputs/")
    parser.add_argument("--notebooklm-export", action="store_true", help="Export NotebookLM Excel bundle and Markdown summary")
    args = parser.parse_args()

    if args.all:
        dataframe, components, total_count = search_pubmed_all(
            search_keyword=args.keyword,
            disease_category=args.category,
            start_year=args.start_year,
            end_year=args.end_year,
            department_terms=_parse_department_terms(args.department_terms),
            max_records=args.max_records,
            email=args.email,
        )
        print(f"Total matching PubMed records: {total_count}")
    else:
        dataframe, components = search_pubmed(
            search_keyword=args.keyword,
            disease_category=args.category,
            start_year=args.start_year,
            end_year=args.end_year,
            department_terms=_parse_department_terms(args.department_terms),
            retmax=args.retmax,
            email=args.email,
        )
    print("PubMed query:")
    print(components.final_query)
    print(f"Retrieved records: {len(dataframe)}")
    if not dataframe.empty:
        print(dataframe[["PMID", "Year", "Title", "Disease area", "Normalized department", "Score"]].to_string(index=False))
    if args.export:
        paths = export_results(
            dataframe,
            disease_area=str(dataframe["Disease area"].iloc[0]) if not dataframe.empty else args.keyword,
            start_year=args.start_year,
            end_year=args.end_year,
        )
        print(f"CSV saved to: {paths['csv']}")
        print(f"Excel saved to: {paths['excel']}")
    if args.notebooklm_export:
        bundle_paths = export_notebooklm_bundle(
            dataframe,
            components,
            args.keyword,
            total_count=total_count if args.all else None,
        )
        print(f"NotebookLM Excel saved to: {bundle_paths['excel']}")
        print(f"NotebookLM Markdown saved to: {bundle_paths['markdown']}")


if __name__ == "__main__":
    main()
