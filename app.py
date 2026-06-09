"""Streamlit UI for the NMS Healthcare Sales Tool prototype."""

from __future__ import annotations

from io import BytesIO

import pandas as pd
import streamlit as st

from disease_keywords import list_categories
from pubmed_search import build_query_components, export_results, search_pubmed, search_pubmed_all
from summarize_results import build_markdown_summary, export_notebooklm_bundle


def _excel_bytes(dataframe: pd.DataFrame) -> bytes:
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        dataframe.to_excel(writer, index=False, sheet_name="PubMed results")
    return buffer.getvalue()


def _optional_year(raw_value: str, label: str) -> int | None:
    value = raw_value.strip()
    if not value:
        return None
    try:
        year = int(value)
    except ValueError as exc:
        raise ValueError(f"{label} must be blank or a numeric year.") from exc
    if year < 1800 or year > 2100:
        raise ValueError(f"{label} must be between 1800 and 2100.")
    return year


def main() -> None:
    st.set_page_config(page_title="NMS Healthcare Sales Tool", layout="wide")
    st.title("NMS Healthcare Sales Tool")
    st.caption("Uses public PubMed metadata only. Do not upload patient-level, private, or hospital-internal data.")

    with st.sidebar:
        st.header("Search settings")
        keyword = st.text_input("Japanese or English disease keyword", value="悪性腫瘍")
        selected_category = st.selectbox("Disease area", ["Auto-detect", *list_categories()])
        disease_category = None if selected_category == "Auto-detect" else selected_category
        start_year_raw = st.text_input("Start year (optional)", value="", placeholder="e.g. 2021")
        end_year_raw = st.text_input("End year (optional)", value="", placeholder="e.g. 2026")
        retrieve_all = st.checkbox("Retrieve all matching records up to a safety cap", value=False)
        retmax = st.number_input("Maximum PubMed records", min_value=1, max_value=500, value=25, step=1)
        max_records = st.number_input("All-record safety cap", min_value=1, max_value=10000, value=1000, step=100)
        department_terms_raw = st.text_input("Optional department terms (comma-separated)", value="")
        email = st.text_input("NCBI email (optional)", value="")
        run_search = st.button("Search PubMed", type="primary")

    try:
        start_year = _optional_year(start_year_raw, "Start year")
        end_year = _optional_year(end_year_raw, "End year")
        department_terms = [term.strip() for term in department_terms_raw.split(",") if term.strip()] or None
        mapped_area, components = build_query_components(keyword, disease_category, start_year, end_year, department_terms)
    except ValueError as exc:
        st.error(str(exc))
        return

    with st.expander("Inspect PubMed query", expanded=False):
        st.write("Disease area:", mapped_area)
        st.write("Disease query:")
        st.code(components.disease_query)
        st.write("Institution query:")
        st.code(components.institution_query)
        if components.year_range_query:
            st.write("Year range query:")
            st.code(components.year_range_query)
        if components.department_query:
            st.write("Department query:")
            st.code(components.department_query)
        st.write("Final query:")
        st.code(components.final_query)

    if not run_search:
        st.info("Enter a keyword and click Search PubMed to retrieve public publication metadata.")
        return

    if not keyword.strip():
        st.error("Please enter a disease keyword.")
        return

    total_count = None
    try:
        with st.spinner("Searching PubMed public metadata..."):
            if retrieve_all:
                dataframe, components, total_count = search_pubmed_all(
                    search_keyword=keyword,
                    disease_category=disease_category,
                    start_year=start_year,
                    end_year=end_year,
                    department_terms=department_terms,
                    max_records=int(max_records),
                    email=email.strip() or None,
                )
            else:
                dataframe, components = search_pubmed(
                    search_keyword=keyword,
                    disease_category=disease_category,
                    start_year=start_year,
                    end_year=end_year,
                    department_terms=department_terms,
                    retmax=int(retmax),
                    email=email.strip() or None,
                )
    except Exception as exc:  # Keep Streamlit friendly for non-technical users.
        st.error(f"PubMed search failed: {exc}")
        return

    if total_count is None:
        st.success(f"Retrieved {len(dataframe)} PubMed records.")
    else:
        st.success(f"Retrieved {len(dataframe)} of {total_count} matching PubMed records.")
    st.dataframe(dataframe, use_container_width=True)

    if dataframe.empty:
        return

    csv_bytes = dataframe.to_csv(index=False, encoding="utf-8-sig").encode("utf-8-sig")
    st.download_button("Download CSV", csv_bytes, file_name="pubmed_results.csv", mime="text/csv")
    st.download_button(
        "Download Excel",
        _excel_bytes(dataframe),
        file_name="pubmed_results.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

    markdown_summary = build_markdown_summary(dataframe, components, keyword, total_count=total_count)
    st.download_button(
        "Download NotebookLM Markdown summary",
        markdown_summary.encode("utf-8"),
        file_name="notebooklm_pubmed_summary.md",
        mime="text/markdown",
    )

    try:
        paths = export_results(dataframe, str(dataframe["Disease area"].iloc[0]), start_year=start_year, end_year=end_year)
        bundle_paths = export_notebooklm_bundle(dataframe, components, keyword, total_count=total_count)
        st.info(
            f"Saved locally: {paths['csv']}, {paths['excel']}, "
            f"{bundle_paths['excel']} and {bundle_paths['markdown']}"
        )
    except Exception as exc:
        st.warning(f"Search succeeded, but local export failed: {exc}")


if __name__ == "__main__":
    main()
