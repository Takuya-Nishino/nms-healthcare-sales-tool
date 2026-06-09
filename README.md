# nms-healthcare-sales-tool

## Overview

This repository contains a Python prototype tool for identifying research-active departments and clinicians at Nippon Medical School using publicly available academic publication data.

The tool supports healthcare industry communication planning by organizing publication activity by disease area, department, author, and research output.

## Scope

Initial target areas:

- Malignant tumors
- Cerebrovascular disease
- Emergency medicine
- Critical care
- Intensive care

## Data Policy

Do not commit:

- Patient-level data
- Hospital internal files
- Personal information
- API keys
- Authentication files
- Output files containing sensitive targeting information

Only source code, specifications, public keyword dictionaries, and dummy examples should be committed.

## Main Files

| File | Role |
|---|---|
| `specification.md` | Functional specification |
| `app.py` | Main application entry point |
| `pubmed_search.py` | PubMed search functions |
| `disease_keywords.py` | Japanese and English disease keyword dictionary |
| `normalize_departments.py` | Department name normalization |
| `scoring.py` | Research activity scoring logic |