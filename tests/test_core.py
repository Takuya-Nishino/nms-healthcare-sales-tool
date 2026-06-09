from __future__ import annotations

import tempfile
import textwrap
import unittest
from pathlib import Path

import pandas as pd

from disease_keywords import build_disease_query_terms, list_categories
from normalize_departments import UNKNOWN_DEPARTMENT, normalize_department
from pubmed_search import build_query_components, export_results, parse_pubmed_xml
from scoring import calculate_score, is_recent_publication


class CorePrototypeTests(unittest.TestCase):
    def test_japanese_keyword_mapping(self) -> None:
        category, terms = build_disease_query_terms("悪性腫瘍")
        self.assertEqual(category, "Malignant tumors")
        self.assertIn("cancer", terms)
        self.assertIn("Emergency medicine", list_categories())

    def test_department_normalization(self) -> None:
        self.assertEqual(normalize_department("Department of Gastrointestinal Surgery"), "Gastrointestinal Surgery")
        self.assertEqual(normalize_department("Unrelated affiliation"), UNKNOWN_DEPARTMENT)

    def test_scoring(self) -> None:
        score, details = calculate_score(
            first_author_nms_flag=True,
            last_author_nms_flag=True,
            nms_affiliation_flag=True,
            publication_year=2026,
            disease_area="Malignant tumors",
            normalized_department="Oncology",
            current_year=2026,
        )
        self.assertEqual(score, 11)
        self.assertIn("last_author_nms +3", details)
        self.assertTrue(is_recent_publication(2022, current_year=2026))
        self.assertFalse(is_recent_publication(2021, current_year=2026))

    def test_query_components(self) -> None:
        disease_area, components = build_query_components("脳卒中", start_year=2020, end_year=2026)
        self.assertEqual(disease_area, "Cerebrovascular disease")
        self.assertIn("stroke", components.disease_query)
        self.assertIn("Nippon Medical School", components.final_query)
        self.assertIn("2020", components.final_query)

    def test_pubmed_xml_parse_and_export(self) -> None:
        xml_text = textwrap.dedent(
            """
            <PubmedArticleSet><PubmedArticle><MedlineCitation><PMID>123456</PMID><Article>
              <Journal><Title>Test Journal</Title><JournalIssue><PubDate><Year>2026</Year></PubDate></JournalIssue></Journal>
              <ArticleTitle>Emergency care study</ArticleTitle>
              <AuthorList>
                <Author><LastName>Yamada</LastName><ForeName>Taro</ForeName><AffiliationInfo><Affiliation>Department of Emergency Medicine, Nippon Medical School Hospital</Affiliation></AffiliationInfo></Author>
                <Author><LastName>Sato</LastName><ForeName>Hanako</ForeName><AffiliationInfo><Affiliation>Department of Emergency Medicine, Nippon Medical School Hospital</Affiliation></AffiliationInfo></Author>
              </AuthorList>
            </Article></MedlineCitation></PubmedArticle></PubmedArticleSet>
            """
        )
        dataframe = parse_pubmed_xml(xml_text, disease_area="Emergency medicine", search_keyword="救急", pubmed_query="test")
        self.assertEqual(dataframe.loc[0, "PMID"], "123456")
        self.assertEqual(dataframe.loc[0, "Normalized department"], "Emergency Medicine")
        self.assertTrue(bool(dataframe.loc[0, "nms_affiliation_flag"]))

        with tempfile.TemporaryDirectory() as tmpdir:
            paths = export_results(pd.DataFrame([{"PMID": "1", "Title": "Example"}]), "Emergency medicine", output_dir=tmpdir)
            self.assertTrue(Path(paths["csv"]).exists())
            self.assertTrue(Path(paths["excel"]).exists())


if __name__ == "__main__":
    unittest.main()
