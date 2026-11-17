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

## S15 checkpoint (historical)

At the close of S15, canonical names and mappings were still proposals. BDA-STEP-10 / S16 subsequently established the source-preserving mapping specification in `configs/data_schema.yaml`; the table below describes that implementation and does not revise the original observations above.

## Generated profile artifacts

The reproducible, source-versioned output directory is `results/dataset_profile/c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45/` and contains yearly, per-column, cross-year schema, and summary reports. Outputs are deterministic for this parser version and source fingerprint. The original CSV files remain unchanged.

## S16 canonical source-preserving view

Schema ID: `trams-canonical-preserve-v1`, schema version 1. Full field-by-year mappings, evidence, confidence, types, and missing-value policies are in `configs/data_schema.yaml`. The canonical Parquet view preserves source values as strings and includes the original ordered fields as `raw_fields_json`, plus source manifest ID, filename year, filename, logical source record number, and a deterministic `source_row_id`. Row-quality flags identify wholly empty or whitespace-only records without excluding them.

| Canonical field | Source mapping | Scope and policy |
|---|---|---|
| `occurrence_year_source` | `ปีที่เกิดเหตุ` in 2019–2024 | Exact source string; no year reconciliation |
| `occurrence_date_source` | `วันที่เกิดเหตุ` in 2019–2024 | Separate from reporting date; no parsing |
| `report_date_source` | `วันที่รายงาน` in 2019–2024 | No filling from occurrence date |
| `province_source` | `จังหวัด` in 2019–2024 | Exact Thai source string; no alias normalization/filtering |
| `source_event_id` | `ACC_CODE` in 2020–2024; absent 2019 | Candidate source ID only; not asserted unique or global |
| `fatality_count_source` | `จำนวนผู้เสียชีวิต` (2019); `ผู้เสียชีวิต` (2020–2024) | Text-preserving count; no severity classification |
| `serious_injury_count_source` | `ผู้บาดเจ็บสาหัส` (2020–2024); absent 2019 | 2019 remains null, not zero |
| `minor_injury_count_source` | `ผู้บาดเจ็บเล็กน้อย` (2020–2024); absent 2019 | 2019 remains null, not zero |
| `weather_source` | `สภาพอากาศ` in 2019–2024 | Exact source category; no grouping |
| `accident_cause_source` | `มูลเหตุสันนิษฐาน` in 2019–2024 | Exact source category; no grouping |
| `first_vehicle_type_source` | `รถคันที่1` in 2020–2024 | 2019 `รถคันที่ 1` retained only in raw fields; equivalence unresolved |
| `location_source` | `บริเวณที่เกิดเหตุ/ลักษณะทาง` (2019); `บริเวณที่เกิดเหตุ` (2020–2024) | Candidate semantic mapping; exact categories not harmonized |
| `collision_characteristics_source` | `ลักษณะการเกิดอุบัติเหตุ` (2019); `ลักษณะการเกิดเหตุ` (2020–2024) | Candidate semantic mapping; exact categories not harmonized |

Road classification and expanded vehicle-detail fields remain in `raw_fields_json`; no production alias is asserted for them. The source profile's year-specific schemas are not forced into a 37- or 38-column identical schema. All original strings and blank values are preserved.

## S16 record and event identity observations

The canonical output contains all 149,906 parsed records: 2019 40,246; 2020 21,239; 2021 20,062; 2022 20,566; 2023 23,841; 2024 23,952. No record was deduplicated or rejected. In 2019, 21,052 records have empty strings in every one of 19 fields; they are retained and flagged `all_fields_empty`. Their meaning and inclusion in the historical study's event population are unresolved.

`ACC_CODE` is absent in 2019. For 2020–2022 and 2024 it is nonempty and unique within each annual file. In 2023, all 23,841 rows have nonempty IDs but only 22,139 distinct values: 1,641 repeated-ID groups account for 1,702 excess rows, and every repeated-ID group contains distinct raw records. No cross-year repeated ID was observed. These observations do not establish whether repeated IDs are separate events or source duplication; therefore no ID-based deduplication is performed and event identity remains unresolved. `source_row_id` uniquely identifies source-row provenance, not an accident event.

The paper reports 129,033 national records. The local source has 149,906 parsed records (+20,873); even an unapproved exclusion of the 21,052 all-empty rows would not authorize claiming a match. Source snapshot, event scope, and filtering semantics remain distinct unresolved questions. Do not compare this national total directly to the paper's 24,037 three-province subset.

Canonical output is git-ignored at `data/canonical/source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__trams-canonical-preserve-v1-0dab0e1479f9-53fdad77/`. Its `artifact_manifest.json` records source and schema IDs, parser, code/config fingerprints, row counts, validation checks, runtime versions, and SHA-256 for output files. Parquet output was read back and checked against streamed per-year counts. The validation establishes preservation and parser/artifact consistency, not paper-level semantic equivalence.

## S17–S25 independent preprocessing view

Mapping ID: `paper-independent-identity-categories-v1`. Configuration: `configs/category_mappings.yaml`. Every output is marked `independent_reconstruction`; the labels and metrics below are not asserted to be the authors' exact coding.

The exact Thai province labels are mapped to three stable region IDs: `กรุงเทพมหานคร` → `BANGKOK`, `ชลบุรี` → `CHONBURI`, and `นครราชสีมา` → `NAKHON_RATCHASIMA`. No alias normalization is applied. The versioned provincial view contains 23,862 source records: Bangkok 11,618, Chonburi 6,808, and Nakhon Ratchasima 5,436. Counts by filename-year and province are in the run's `province_year_counts.csv`. The 149,906 input canonical rows reconcile as 23,862 selected and 126,044 outside these exact labels or missing a province. The 21,052 all-empty 2019 rows are retained in the immutable source and canonical artifact; because no province is recorded, they do not enter the selected-province view. No row is deduplicated.

| Independent field/view | Source and transformation | Missingness and semantic limits |
|---|---|---|
| `region` | Exact observed `จังหวัด` label using the three mappings above | Other, blank, or unrecognized values remain outside the provincial view; no fuzzy aliases |
| `raw_time` / `time_period` | `เวลา`; strict supported clock or Excel day-fraction parser; Table II minute bins | Missing stays null; malformed nonempty time is flagged and excluded only from transaction eligibility |
| `raw_month` / `occurrence_month` | `วันที่เกิดเหตุ`; strict D/M/YYYY, ISO, or supported Excel serial parsing | Invalid/missing stays null and is reported; calendar convention remains an author-evidence limitation |
| `raw_road` / `category_road` | 2020–2024 `สายทางหน่วยงาน`; exact observed mappings for highway, rural highway, expressway | No 2019 field; all other values are preserved as identity-token categories |
| `raw_vehicle` / `category_vehicle` | 2020–2024 `รถคันที่1`; first-vehicle value retained as identity category | 2019 `รถคันที่ 1` not equated; not a complete set of involved vehicles |
| `raw_location` / `category_location` | 2019 `บริเวณที่เกิดเหตุ/ลักษณะทาง`; 2020–2024 `บริเวณที่เกิดเหตุ` | Exact identity tokens; paper's 63-to-25 grouping unavailable |
| `raw_collision` / `category_collision` | 2019 `ลักษณะการเกิดอุบัติเหตุ`; 2020–2024 `ลักษณะการเกิดเหตุ` | Exact identity tokens; paper's 92-to-30 grouping unavailable |
| `raw_cause` / `category_cause` | `มูลเหตุสันนิษฐาน` in all years | Exact identity tokens; multi-cause parsing/grouping not inferred |
| `raw_weather` / `category_weather` | `สภาพอากาศ`; four literal observed labels map to clear/rain/cloud/other codes, remaining labels preserve identity | Fog/smoke/dust composite is not forced into a paper category |
| `fatalities_count`, `serious_injury_count`, `minor_injury_count` / `severity_label` | Strict nonnegative integer counts; independent record-level priority fatal > serious > minor, requiring all three values | 2019 serious/minor fields absent; never zero-filled. Mixed outcome flags and source counts remain available. Paper unit/priority semantics remain unresolved. |
| `items` | Sorted unique predictor category tokens plus exactly one severity token for classifiable eligible rows | Null factors are omitted; missing mask retained. Transactions have variable item counts and are not certified paper-equivalent. |
| `X_*` and `y` | One-hot predictor categories with a separate severity label | 185 observed predictor dimensions for this transaction population; paper reports 132. No 132-column coercion or target matching. |

Of the 23,862 selected source records, 20,632 received independent severity labels and 3,230 remained unclassified due to absent 2019 subtype fields. Independent record-label counts (FATAL/MAJOR/MINOR) are Bangkok 190/216/9,790, Chonburi 254/233/5,391, and Nakhon Ratchasima 441/260/3,857; these are not Table I people counts. Current transaction eligibility requires filename year ≥2020, a complete class label, valid-or-missing temporal parses, and nonmissing road and first-vehicle categories; 10,656 records pass. This eligibility and identity fallback are engineering choices, not recovered author rules. The item-array and one-hot outputs contain the same 10,656 `source_row_id` values; one-hot cells are binary, one feature per observed factor category, with `y` excluded from X and included once in items.

| Factor | Selected records missing/unavailable | Selected records with category |
|---|---:|---:|
| Time | 0 | 23,862 |
| Road | 3,230 | 20,632 |
| Month | 9,357 | 14,505 |
| Vehicle | 4,278 | 19,584 |
| Location | 1,382 | 22,480 |
| Collision | 469 | 23,393 |
| Cause | 1,214 | 22,648 |
| Weather | 64 | 23,798 |

## S17–S25 published comparison and output locations

Paper Table I totals 24,037 **individuals affected** across the selected provinces. Local 23,862 is a **source-record count**, so the totals are not directly comparable. The local people-count sums are incomplete for serious/minor outcomes because 2019 subtype fields are absent. The generated `table_i_person_count_comparison.csv` records that coverage explicitly. Counts were not forced to paper targets.

For selected 2023 provinces, 294 `ACC_CODE` groups repeat across 612 records (318 excess records); no duplicate ID or record is removed. The complete 2023 file audit in the S16 log records 1,641 repeated-ID groups and 1,702 excess rows, each duplicate group containing distinct raw rows. Event identity remains unresolved.

Final run artifact ID: `source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__paper-independent-identity-categories-v1-0dab0e14-e35791df-79e4fe83`. Outputs are under matching versioned paths in `data/provincial/`, `data/categorical/`, `data/transactions/`, `results/paper_preprocessing/`, and `visualizations/paper_preprocessing/`. The JSON manifest under `artifacts/manifests/` contains source/config/code and output fingerprints, row counts, and validation status. Two SVGs show selected source-record counts by year and independent event-severity counts; neither plots Table I people counts.

The earlier generated run with suffix `2e3ca7fa` is retained as historical output and is superseded. Its summary included a misleading arithmetic subtraction between source-record and paper-person counts; the final `79e4fe83` summary encodes this as `NOT_COMPARABLE_DIFFERENT_UNITS`. Use only the final manifest-bound output for subsequent review. Exact source snapshot, author category maps, severity semantics and 132-dimensional vocabulary remain unresolved.
