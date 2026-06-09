# Specification: NMS Healthcare Sales Tool

## 1. Project Purpose

This project develops a Python-based prototype tool to support healthcare industry communication planning for Nippon Medical School.

The tool identifies research-active departments and clinicians by using publicly available academic publication data, mainly PubMed. It organizes publication activity by disease area, department, author role, and research output.

The initial focus is not patient-level analytics. The tool must not use patient data, hospital internal files, or non-public personal information.

---

## 2. Core Concept

Healthcare companies often need to understand which clinical departments and researchers are active in specific disease areas.

This tool should help identify:

* Which departments at Nippon Medical School publish in specific clinical areas
* Which clinicians or researchers appear as first or last authors
* Which disease areas have strong academic activity
* Which departments may be relevant for medical affairs, clinical collaboration, or product communication planning

The tool should be designed as a local, modular Python prototype first. A Streamlit interface may be added after the core functions work.

---

## 3. Target Institution

The target institution is Nippon Medical School and its affiliated hospitals.

Institution affiliation keywords should include:

* Nippon Medical School
* Nippon Medical School Hospital
* Nippon Medical School Chiba Hokusoh Hospital
* Nippon Medical School Musashi Kosugi Hospital
* Nippon Medical School Tama Nagayama Hospital
* NMS Hospital
* NMS Chiba Hokusoh Hospital
* NMS Musashi Kosugi Hospital
* NMS Tama Nagayama Hospital

The institution search logic should be explicit and easy to modify.

---

## 4. Initial Disease and Clinical Areas

The initial version should focus on the following clinical areas:

1. Malignant tumors
2. Cerebrovascular disease
3. Emergency medicine
4. Critical care
5. Intensive care
6. Perioperative medicine

The system should accept Japanese input and internally map it to appropriate English PubMed search terms.

---

## 5. Disease Keyword Mapping

### 5.1 Malignant tumors

Japanese input examples:

* 悪性腫瘍
* がん
* 癌
* 腫瘍
* 消化器癌
* 胃癌
* 大腸癌
* 肺癌
* 乳癌
* 肝癌
* 膵癌

English PubMed terms:

* cancer
* carcinoma
* malignant tumor
* malignancy
* neoplasm
* gastric cancer
* colorectal cancer
* colon cancer
* rectal cancer
* lung cancer
* breast cancer
* liver cancer
* hepatocellular carcinoma
* pancreatic cancer
* gastrointestinal cancer

Mapped category name:

* Malignant tumors

---

### 5.2 Cerebrovascular disease

Japanese input examples:

* 脳血管疾患
* 脳卒中
* 脳梗塞
* 脳出血
* くも膜下出血
* 一過性脳虚血発作
* TIA

English PubMed terms:

* cerebrovascular disease
* stroke
* ischemic stroke
* cerebral infarction
* brain infarction
* intracerebral hemorrhage
* cerebral hemorrhage
* subarachnoid hemorrhage
* transient ischemic attack
* TIA

Mapped category name:

* Cerebrovascular disease

---

### 5.3 Emergency medicine

Japanese input examples:

* 救急
* 救命救急
* 救急医療
* 救急外来
* 外傷
* 蘇生
* 急性期

English PubMed terms:

* emergency medicine
* emergency department
* emergency care
* emergency medical service
* acute care
* trauma
* resuscitation
* critical illness
* emergency surgery

Mapped category name:

* Emergency medicine

---

### 5.4 Critical care

Japanese input examples:

* 集中治療
* 重症患者
* 重症
* ICU
* 敗血症
* ショック
* 人工呼吸
* 多臓器不全

English PubMed terms:

* critical care
* critically ill
* critical illness
* intensive care
* ICU
* sepsis
* septic shock
* shock
* mechanical ventilation
* respiratory failure
* multiple organ failure
* organ dysfunction

Mapped category name:

* Critical care

---

### 5.5 Intensive care

Japanese input examples:

* 集中治療
* ICU
* 集中治療室
* 人工呼吸管理
* ICU入室
* ICU退室

English PubMed terms:

* intensive care
* intensive care unit
* ICU
* mechanical ventilation
* ventilated patients
* ICU admission
* ICU discharge
* intensive care medicine

Mapped category name:

* Intensive care

---

### 5.6 Perioperative medicine

Japanese input examples:

* 周術期
* 手術
* 麻酔
* 術後合併症
* 術後せん妄
* 術後死亡
* 術前リスク
* 術中管理

English PubMed terms:

* perioperative medicine
* surgery
* anesthesia
* anaesthesia
* postoperative complication
* postoperative complications
* postoperative delirium
* postoperative mortality
* preoperative risk
* intraoperative management
* surgical outcomes

Mapped category name:

* Perioperative medicine

---

## 6. Functional Requirements

## 6.1 Japanese keyword input

The system must accept Japanese clinical terms.

Example input:

悪性腫瘍

The system should map this to English PubMed terms such as:

cancer OR carcinoma OR malignancy OR neoplasm

The mapping should be defined in `disease_keywords.py`.

---

## 6.2 PubMed query construction

The system should construct PubMed search queries using:

* Disease or clinical area terms
* Nippon Medical School affiliation terms
* Optional publication year range
* Optional department-related terms

Example query concept:

("Nippon Medical School"[Affiliation]) AND (cancer OR carcinoma OR malignancy OR neoplasm)

The query construction should be implemented in `pubmed_search.py`.

The query builder should keep the following elements separate:

* disease query
* institution query
* year range query
* optional department query
* final combined query

This is required so that each component can be inspected and modified.

---

## 6.3 PubMed search

The system should search PubMed using NCBI E-utilities.

The first version should use:

* esearch for PMID retrieval
* efetch or esummary for article metadata retrieval

The output should be parsed into a pandas DataFrame.

Required output columns:

| Column                | Description                               |
| --------------------- | ----------------------------------------- |
| PMID                  | PubMed ID                                 |
| Title                 | Article title                             |
| Year                  | Publication year                          |
| Journal               | Journal name                              |
| Authors               | Full author list if available             |
| First author          | First listed author                       |
| Last author           | Last listed author                        |
| Affiliation           | Affiliation text if available             |
| Disease area          | Mapped disease category                   |
| Search keyword        | Original Japanese or English input        |
| PubMed query          | Final PubMed query used                   |
| Normalized department | Department after rule-based normalization |
| Score                 | Research activity score                   |

---

## 6.4 Department normalization

The tool should normalize department names using explicit keyword rules.

The logic should be implemented in `normalize_departments.py`.

Examples:

| Raw affiliation text                               | Normalized department        |
| -------------------------------------------------- | ---------------------------- |
| Department of Emergency and Critical Care Medicine | Emergency and Critical Care  |
| Department of Emergency Medicine                   | Emergency Medicine           |
| Department of Critical Care Medicine               | Critical Care                |
| Department of Intensive Care Medicine              | Intensive Care               |
| Department of Anesthesiology                       | Anesthesiology               |
| Department of Anesthesiology and Pain Medicine     | Anesthesiology               |
| Department of Neurosurgery                         | Neurosurgery                 |
| Department of Neurology                            | Neurology                    |
| Department of Stroke Medicine                      | Stroke Medicine              |
| Department of Gastrointestinal Surgery             | Gastrointestinal Surgery     |
| Department of Surgery                              | Surgery                      |
| Department of Respiratory Medicine                 | Respiratory Medicine         |
| Department of Gastroenterology                     | Gastroenterology             |
| Department of Oncology                             | Oncology                     |
| Department of Hematology                           | Hematology                   |
| Department of Radiology                            | Radiology                    |
| Department of Pathology                            | Pathology                    |
| Department of Medical Informatics                  | Medical Informatics          |
| Department of Health Policy and Management         | Health Policy and Management |

If no rule matches, the normalized department should be:

Unknown

The department normalization rules must be easy to edit.

---

## 6.5 Author role detection

The system should identify:

* First author
* Last author

If affiliation data allow author-level affiliation detection, the system should determine whether the first or last author is affiliated with Nippon Medical School.

If author-level affiliation is not available, the system should use article-level affiliation as a fallback and avoid overclaiming.

The output should include transparent flags:

| Column                | Description                                                    |
| --------------------- | -------------------------------------------------------------- |
| first_author          | First author name                                              |
| last_author           | Last author name                                               |
| first_author_nms_flag | Whether first author appears affiliated with NMS if detectable |
| last_author_nms_flag  | Whether last author appears affiliated with NMS if detectable  |
| nms_affiliation_flag  | Whether any affiliation contains NMS-related terms             |

---

## 6.6 Scoring

The research activity score should be transparent and rule-based in the initial version.

Implement the scoring logic in `scoring.py`.

Initial scoring rule:

| Condition                                   | Points |
| ------------------------------------------- | -----: |
| First author from target institution        |     +3 |
| Last author from target institution         |     +3 |
| Any affiliation contains target institution |     +2 |
| Publication within the last 5 years         |     +1 |
| Disease area matched                        |     +1 |
| Department successfully normalized          |     +1 |

The score should be returned as an integer.

The function should also return a score explanation, such as:

* first_author_nms +3
* last_author_nms +3
* nms_affiliation +2
* recent_publication +1
* disease_area_matched +1
* department_normalized +1

The output should include:

| Column        | Description                                    |
| ------------- | ---------------------------------------------- |
| Score         | Total score                                    |
| Score details | Human-readable explanation of score components |

---

## 6.7 Export

The system should export search results to:

* CSV
* Excel

Default output folder:

outputs/

The export filename should include:

* disease area
* date of execution
* optional year range

Example:

outputs/malignant_tumors_pubmed_results_20260609.xlsx

The system must not commit generated output files to GitHub.

---

## 6.8 Streamlit interface

A Streamlit interface may be implemented after the core functions work.

The first interface should include:

* Text input for Japanese or English keyword
* Disease area selection
* Year range input
* Maximum number of PubMed records
* Search button
* Results table
* Download CSV button
* Download Excel button

The Streamlit app should be implemented in `app.py`.

The app should use functions from:

* `disease_keywords.py`
* `pubmed_search.py`
* `normalize_departments.py`
* `scoring.py`

---

## 7. Non-functional Requirements

The implementation must satisfy the following:

* Python 3.11 compatible
* Modular code
* Minimal hard-coding
* Public data only
* No patient-level data
* No hospital internal data
* No API keys committed to GitHub
* No output files committed to GitHub
* Clear error handling
* Clear comments for key functions
* Functions should be testable independently

---

## 8. File Responsibilities

| File                       | Responsibility                                          |
| -------------------------- | ------------------------------------------------------- |
| `README.md`                | Project overview and usage                              |
| `specification.md`         | Functional and technical specification                  |
| `requirements.txt`         | Python package dependencies                             |
| `.gitignore`               | Prevent data, outputs, and secrets from being committed |
| `disease_keywords.py`      | Japanese-to-English keyword mapping                     |
| `pubmed_search.py`         | PubMed query builder, search, and parsing               |
| `normalize_departments.py` | Department normalization rules                          |
| `scoring.py`               | Transparent research activity scoring                   |
| `app.py`                   | Streamlit application entry point                       |

---

## 9. Expected Initial Repository Structure

nms-healthcare-sales-tool/
├─ README.md
├─ specification.md
├─ requirements.txt
├─ .gitignore
├─ app.py
├─ pubmed_search.py
├─ disease_keywords.py
├─ normalize_departments.py
├─ scoring.py
├─ data/
│  └─ .gitkeep
└─ outputs/
└─ .gitkeep

---

## 10. Initial Development Order

The implementation should proceed in the following order:

1. Implement `disease_keywords.py`
2. Implement `normalize_departments.py`
3. Implement `scoring.py`
4. Implement PubMed query builder in `pubmed_search.py`
5. Implement PubMed search and parsing in `pubmed_search.py`
6. Implement CSV and Excel export
7. Implement Streamlit UI in `app.py`
8. Perform a small test search
9. Review output fields and scoring
10. Refine disease and department rules

---

## 11. Safety and Data Governance

This repository must not contain:

* Patient-level clinical data
* DPC data
* EHR data
* Hospital internal operational files
* Non-public physician lists
* Email addresses obtained from internal sources
* API keys
* Passwords
* Access tokens
* `.env` files
* Output files containing sensitive targeting information

The repository may contain:

* Source code
* Public keyword dictionaries
* Specifications
* Dummy examples
* Publicly available PubMed metadata
* Documentation

If there is uncertainty about whether a file should be committed, do not commit it.

---

## 12. Definition of Done for Initial Version

The initial version is complete when the following are satisfied:

* A Japanese disease keyword can be entered
* The keyword is mapped to English PubMed terms
* A PubMed query is constructed using Nippon Medical School affiliation terms
* PubMed records are retrieved
* Results are parsed into a pandas DataFrame
* Department names are normalized
* A transparent score is calculated
* Results can be exported to CSV and Excel
* The app can be launched locally using Streamlit

Expected launch command:

streamlit run app.py

---

## 13. Initial Codex Instruction

When using Codex, the first instruction should be:

Please read README.md and specification.md first.

Implement the initial version of this Python prototype.

Priority:

1. disease_keywords.py
2. normalize_departments.py
3. scoring.py
4. pubmed_search.py
5. app.py

Requirements:

* Python 3.11 compatible.
* Do not use private data.
* Do not hard-code patient-level or hospital-internal data.
* Support Japanese disease keyword input.
* Convert Japanese clinical terms into English PubMed query terms.
* Search PubMed using Nippon Medical School affiliation terms.
* Normalize department names.
* Calculate transparent research activity scores.
* Export results to CSV and Excel.
* Keep the implementation modular and readable.
