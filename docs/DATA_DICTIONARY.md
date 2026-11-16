# TRAMS Source Data Dictionary

## Scope and provenance

This document describes the six immutable annual source CSVs as observed during BDA-STEP-09 (Master Guide S15). It records source header names verbatim, including Thai text and capitalization. It does not define semantic equivalence between years or perform canonicalization.

- Source directory: `data/raw/trams_2019_2024/`
- Source manifest: `artifacts/manifests/raw_sources.json`
- Source ID: `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`
- Parser: Python 3.12.3 standard-library `csv.reader`, strict UTF-8 decoding, `newline=""`, strict CSV quoting, comma delimiter detected from a bounded sample.
- Files were streamed one at a time. No values were normalized, deduplicated, transformed, or province-filtered.
- No data types are inferred in this profile. Empty strings are counted as missing/empty; whitespace-only fields are counted separately and retained. Literal tokens such as `NULL`, `NA`, or Thai text are not treated as missing by assumption.

## Yearly source inventory

| Year | File | Bytes | SHA-256 | Parsed data records | Columns | Physical lines | Encoding |
|---:|---|---:|---|---:|---:|---:|---|
| 2019 | `accident2019.csv` | 9,186,050 | `6c91ec98dc101ed6f9bf6899242db2d256e3a4a971d540033b14985838060988` | 40,246 | 19 | 40,247 | UTF-8 with BOM |
| 2020 | `accident2020.csv` | 11,039,682 | `b6511b50ae27eda5414267f366d39016948ea95290e5274e41823441f3546d3c` | 21,239 | 38 | 21,240 | UTF-8 with BOM |
| 2021 | `accident2021.csv` | 10,379,365 | `044f8ae0a918ec25139bef24257fe274fd17d9bfab2512c0780a7a4bbf5d50f0` | 20,062 | 38 | 20,063 | UTF-8 with BOM |
| 2022 | `accident2022.csv` | 10,567,379 | `6f7c543a302906925e32fbf6b8da5d2b1920266489ae1c978fd9887d63c4698e` | 20,566 | 38 | 20,567 | UTF-8 with BOM |
| 2023 | `accident2023.csv` | 12,093,622 | `4d6dbfa4b8e1f4dd476d81062a01c10a858b7acd174fef20cb18f29ad2fbbd55` | 23,841 | 38 | 23,842 | UTF-8 with BOM |
| 2024 | `accident2024.csv` | 11,260,816 | `2ca1e832a4fa8d29ef6adfe52623a9b447a7f0b12e61e6e7e795a1b6e4be4a10` | 23,952 | 38 | 23,953 | UTF-8 with BOM |

Every file parsed with comma delimiters, no duplicate or empty header names, no unequal-width records, and no multiline quoted data records. Parsed record counts are logical CSV records excluding the header; physical line counts are reported separately. Exact per-column empty, absent, nonempty, and whitespace-only counts are in `results/dataset_profile/<source_id>/column_profile.csv`.

## Observed column structure

Thirteen exact header names occur in all six annual files:

`LATITUDE`, `LONGITUDE`, `จังหวัด`, `ปีที่เกิดเหตุ`, `มูลเหตุสันนิษฐาน`, `รวมจำนวนผู้บาดเจ็บ`, `วันที่รายงาน`, `วันที่เกิดเหตุ`, `สภาพอากาศ`, `สายทาง`, `หน่วยงาน`, `เวลา`, `เวลาที่รายงาน`.

The 2019 file has 19 columns. Its six names outside the common set are: `ก.ม.`, `รถคันที่ 1`, `บริเวณที่เกิดเหตุ/ลักษณะทาง`, `ลักษณะการเกิดอุบัติเหตุ`, `จำนวนรถที่เกิดเหตุ (รวมคันที่ 1)`, and `จำนวนผู้เสียชีวิต`.

The 2020–2024 files share 38 columns and have 25 names outside the six-year common set. These include `ACC_CODE`, `KM`, `รหัสสายทาง`, `สายทางหน่วยงาน`, a vehicle-count/detail block, and fields for serious/minor injuries. The complete original names, positions, and per-year counts are preserved in `column_profile.csv` and `cross_year_schema.json`.

`รถคันที่ 1` (2019) and `รถคันที่1` (2020–2024) normalize to the same punctuation-insensitive name. This is only a possible matching candidate; semantic identity requires source-codebook review. Other apparent legacy/new field pairs (for example, `ก.ม.` / `KM`, or the differently worded location and collision fields) are not treated as equivalent by this profiler. Common-column relative order also differs between 2019 and the later files; the schema report uses 2019 as its reference order.

## Missingness and structural quality

| Year | Missing or empty cells | Absent cells from short rows | Nonempty cells | Malformed-width records |
|---:|---:|---:|---:|---:|
| 2019 | 401,827 | 0 | 362,847 | 0 |
| 2020 | 3,502 | 0 | 803,580 | 0 |
| 2021 | 3,876 | 0 | 758,480 | 0 |
| 2022 | 5,940 | 0 | 775,568 | 0 |
| 2023 | 4,920 | 0 | 901,038 | 0 |
| 2024 | 26,229 | 0 | 883,947 | 0 |

The per-column `missing_or_empty_count` includes zero-length fields and any absent position in a short row; `absent_field_count` is also reported separately. Whitespace-only values are separately recorded and retained. Each source file passed strict UTF-8 decoding and strict CSV parsing. These findings describe structural parse quality only; they do not validate field meaning, dates, numeric types, event identities, or the semantics of source missing-value tokens.

## Comparison with the paper

The paper reports 129,033 national source records and 37 source attributes. The six local files contain **149,906 parsed data records**, a difference of **+20,873** from the reported total. The local headers contain 19 columns in 2019 and 38 columns in each of 2020–2024. This does not establish the same source snapshot, population, event-year coverage, or attribute definition as the paper; no attempt was made to force a match. The paper's 24,037 three-province subset is not directly comparable to these unfiltered national file totals.

## Future canonical fields (proposals only)

No canonical field names are approved or created by S15. Canonical names, mappings, source-year aliases, type rules, event identity, and rejection policies belong to later S16 work after review of the complete profile and source metadata. The exact original headers in the generated profile remain the observed source dictionary; the alias candidate above is not a mapping decision.

## Generated profile artifacts

The reproducible, source-versioned output directory is `results/dataset_profile/c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45/` and contains yearly, per-column, cross-year schema, and summary reports. Outputs are deterministic for this parser version and source fingerprint. The original CSV files remain unchanged.
