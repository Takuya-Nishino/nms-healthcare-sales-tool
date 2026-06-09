"""Create NotebookLM-friendly summaries from PubMed search results."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pandas as pd

if TYPE_CHECKING:
    from pubmed_search import QueryComponents
else:
    QueryComponents = Any


def summarize_departments(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Summarize result counts and scores by normalized department."""

    if dataframe.empty:
        return pd.DataFrame(columns=["Normalized department", "Publications", "Average score", "Max score", "Recent publications"])
    grouped = dataframe.groupby("Normalized department", dropna=False)
    summary = grouped.agg(
        Publications=("PMID", "count"),
        Average_score=("Score", "mean"),
        Max_score=("Score", "max"),
        Recent_publications=("Year", lambda values: sum(int(year) >= date.today().year - 4 for year in values if str(year).isdigit())),
    ).reset_index()
    return summary.rename(columns={"Average_score": "Average score", "Max_score": "Max score", "Recent_publications": "Recent publications"}).sort_values(
        ["Publications", "Average score"], ascending=[False, False]
    )


def summarize_authors(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Summarize first/last author activity."""

    if dataframe.empty:
        return pd.DataFrame(columns=["Author", "First author papers", "Last author papers", "Total role papers"])

    first = dataframe["First author"].dropna().loc[lambda series: series != ""].value_counts().rename("First author papers")
    last = dataframe["Last author"].dropna().loc[lambda series: series != ""].value_counts().rename("Last author papers")
    summary = pd.concat([first, last], axis=1).fillna(0).astype(int)
    summary["Total role papers"] = summary["First author papers"] + summary["Last author papers"]
    return summary.reset_index(names="Author").sort_values("Total role papers", ascending=False)


def summarize_disease_areas(dataframe: pd.DataFrame) -> pd.DataFrame:
    """Summarize records by disease area."""

    if dataframe.empty:
        return pd.DataFrame(columns=["Disease area", "Publications", "Average score"])
    return (
        dataframe.groupby("Disease area", dropna=False)
        .agg(Publications=("PMID", "count"), Average_score=("Score", "mean"))
        .reset_index()
        .rename(columns={"Average_score": "Average score"})
        .sort_values("Publications", ascending=False)
    )


def build_query_log(components: QueryComponents, search_keyword: str, total_count: int | None = None) -> pd.DataFrame:
    """Build a one-row query log for Excel export."""

    return pd.DataFrame(
        [
            {
                "Search keyword": search_keyword,
                "Disease query": components.disease_query,
                "Institution query": components.institution_query,
                "Year range query": components.year_range_query or "",
                "Department query": components.department_query or "",
                "Final PubMed query": components.final_query,
                "Total matching PubMed records": total_count if total_count is not None else "not requested",
                "Generated date": date.today().isoformat(),
            }
        ]
    )


def _to_markdown_table(dataframe: pd.DataFrame) -> str:
    """Return a simple Markdown table without optional pandas dependencies."""

    if dataframe.empty:
        return ""
    columns = [str(column) for column in dataframe.columns]
    lines = ["| " + " | ".join(columns) + " |", "| " + " | ".join("---" for _ in columns) + " |"]
    for _, row in dataframe.iterrows():
        values = [str(row[column]).replace("\n", " ").replace("|", "\\|") for column in dataframe.columns]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def build_markdown_summary(dataframe: pd.DataFrame, components: QueryComponents, search_keyword: str, total_count: int | None = None) -> str:
    """Create a Markdown report that can be uploaded to NotebookLM."""

    departments = summarize_departments(dataframe).head(10)
    authors = summarize_authors(dataframe).head(10)
    disease_areas = summarize_disease_areas(dataframe)
    lines = [
        "# NMS PubMed Activity Summary",
        "",
        "## Search condition",
        f"- Search keyword: {search_keyword}",
        f"- Retrieved records: {len(dataframe)}",
        f"- Total matching PubMed records: {total_count if total_count is not None else 'not requested'}",
        "- Data source: PubMed public metadata",
        "- PDF policy: publisher PDFs and university-contracted PDFs are not included",
        "",
        "## PubMed query",
        "```text",
        components.final_query,
        "```",
        "",
        "## Top departments",
        _to_markdown_table(departments) if not departments.empty else "No department data.",
        "",
        "## Top authors by first/last author roles",
        _to_markdown_table(authors) if not authors.empty else "No author data.",
        "",
        "## Disease area summary",
        _to_markdown_table(disease_areas) if not disease_areas.empty else "No disease area data.",
        "",
        "## High-score publications",
    ]
    high_score_columns = ["PMID", "Year", "Title", "Journal", "Normalized department", "Score", "PubMed URL"]
    existing_columns = [column for column in high_score_columns if column in dataframe.columns]
    high_score = dataframe.sort_values(["Score", "Year"], ascending=[False, False]).head(20) if not dataframe.empty else dataframe
    lines.append(_to_markdown_table(high_score[existing_columns]) if not high_score.empty else "No publication data.")
    return "\n".join(lines) + "\n"


def export_notebooklm_bundle(
    dataframe: pd.DataFrame,
    components: QueryComponents,
    search_keyword: str,
    output_dir: str | Path = "outputs",
    total_count: int | None = None,
) -> dict[str, Path]:
    """Export Excel with summary sheets plus a Markdown report for NotebookLM."""

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    base_name = f"notebooklm_pubmed_bundle_{date.today():%Y%m%d}"
    excel_path = output_path / f"{base_name}.xlsx"
    markdown_path = output_path / f"{base_name}.md"

    with pd.ExcelWriter(excel_path, engine="openpyxl") as writer:
        dataframe.to_excel(writer, sheet_name="All results", index=False)
        summarize_departments(dataframe).to_excel(writer, sheet_name="Department summary", index=False)
        summarize_authors(dataframe).to_excel(writer, sheet_name="Author summary", index=False)
        summarize_disease_areas(dataframe).to_excel(writer, sheet_name="Disease summary", index=False)
        build_query_log(components, search_keyword, total_count).to_excel(writer, sheet_name="Query log", index=False)

    markdown_path.write_text(build_markdown_summary(dataframe, components, search_keyword, total_count), encoding="utf-8")
    return {"excel": excel_path, "markdown": markdown_path}
