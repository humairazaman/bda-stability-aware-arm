# BDA-STEP-10 — S16 Canonical Schema and Event Identity

**Date:** 17 November 2026  
**Project phase:** Original-paper source audit and canonical ingestion  
**Status:** VERIFIED for source-preserving canonicalization, source/count checks, and the implemented event-ID audit. Event identity and specified cross-year semantics remain unresolved.

## 1. Objective

Create an evidence-based, versioned canonical view of the six manifest-verified TRAMS CSVs, add deterministic source-row provenance, audit candidate event identifiers, preserve every accepted source value, and validate the Parquet output. This step did not filter provinces, group categories, classify severity, encode features, sample, or mine rules.

## 2. Initial conditions and dependencies

- Repository: `/home/humaira/projects/bda_stability_aware_arm`; branch `master`; initial working tree clean; HEAD `d61fabada4ff317eb76b9ece2530fa25fbc842f5`.
- Existing environment: Python 3.12.3, Java 17.0.21.0.3, PySpark 4.3.0, Py4J 0.10.9.9. No dependency was installed or upgraded.
- Master Guide S15 profile and source manifest were the input boundary. Source manifest ID: `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`.
- Expected six-file inventory, S15 source sizes/hashes, strict UTF-8-with-BOM decoding and comma delimiter were checked before parsing. The implementation rechecked source fingerprints before and after ingestion.
- The official MOT Data Dictionary was used only for source-field semantic descriptions. The original paper remains authority for its reported method and does not establish that the current local files are its historical snapshot.

## 3. Files created or modified

- Created `configs/data_schema.yaml` — JSON-compatible YAML, schema `trams-canonical-preserve-v1`, version 1.
- Created `src/bda_arm/shared/ingestion.py` — strict streaming CSV ingestion, schema/profile checks, deterministic provenance IDs, SQLite-backed event/duplicate audit, quality report, and PySpark Parquet write/read-back validation.
- Created `tests/test_ingestion.py` — eleven synthetic unit cases.
- Updated `docs/DATA_DICTIONARY.md` — S16 year-aware mappings, row-quality and identity findings.
- Updated `docs/PROGRESS.md` — S16 status, counts, artifact, and next ticket.
- Updated `docs/DECISION_LOG.md` — supported evidence and no-deduplication boundary.
- Created this implementation log.
- Generated ignored output under `data/canonical/`; no source CSV or existing research module was altered.

## 4. Canonical mapping and preservation policy

All original source header/value pairs are serialized into `raw_fields_json` in source-header order and source strings are not trimmed, parsed, recoded, or converted. The record also contains manifest ID, filename-derived source year, source filename, one-based logical record number, and `source_row_id = SHA256(source_id || NUL || year || NUL || record_number)`. This row key is provenance identity, not event identity. `row_quality_flags_json` marks wholly empty or whitespace-only rows without excluding them.

The schema maps evidenced occurrence year/date and report date, province, weather, cause, location/collision candidates, fatalities, and later-year injury counts. Numeric/date source values remain strings. The official event-code candidate `ACC_CODE` is mapped for 2020–2024 only. Serious/minor injury fields and `ACC_CODE` are absent in 2019 and map to null, never zero. `รถคันที่ 1` (2019) is not mapped to the `รถคันที่1` canonical field used in 2020–2024 because the spacing difference alone does not establish equivalence. Candidate road classification and vehicle-detail aggregates remain unmapped; their original columns remain in `raw_fields_json`.

The schema preserves the 2019 19-column structure and later 38-column source layouts. No attempt was made to force the source into the paper's reported 37 attributes.

## 5. Commands and actions

Commands executed from the repository root:

```text
PYTHONPATH=src .venv/bin/python -m unittest tests.test_ingestion
PYTHONPATH=src .venv/bin/python -m py_compile src/bda_arm/shared/ingestion.py
PYTHONPATH=src .venv/bin/python -m bda_arm.shared.ingestion
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests
git status --short --branch
git diff --check
```

The first sandboxed Spark startup failed because the sandbox denied localhost socket creation. The same approved command was rerun with the required execution permission; existing local PySpark then completed successfully. No workaround, package installation, or remote service was used. Spark used `local[2]`, 2 GiB driver memory, and four shuffle partitions.

## 6. Source rows, yearly counts, and comparison

| Year | Columns | Rows read | Canonical rows | Rejected | All fields empty (retained) |
|---:|---:|---:|---:|---:|---:|
| 2019 | 19 | 40,246 | 40,246 | 0 | 21,052 |
| 2020 | 38 | 21,239 | 21,239 | 0 | 0 |
| 2021 | 38 | 20,062 | 20,062 | 0 | 0 |
| 2022 | 38 | 20,566 | 20,566 | 0 | 0 |
| 2023 | 38 | 23,841 | 23,841 | 0 | 0 |
| 2024 | 38 | 23,952 | 23,952 | 0 | 0 |
| **Total** | — | **149,906** | **149,906** | **0** | **21,052** |

The reported paper national total is 129,033, so the unfiltered local total is 20,873 higher. The local data were not filtered to approach the paper number. The local six-year total is not the paper's 24,037 selected three-province population; no such comparison is asserted.

Every 2019 all-empty row has 19 empty source strings, is retained in Parquet, and carries `all_fields_empty`. No whitespace-only all-fields rows were observed. No malformed-width record reached ingestion because S15 found none; ingestion independently fails closed if a record width differs rather than silently discarding it. All 149,906 input records reconcile with 149,906 accepted and zero rejected rows.

## 7. Event identity and duplicate findings

- 2019 has no `ACC_CODE`; all 40,246 records are unavailable for this ID-based uniqueness test.
- 2020: 21,239 nonempty IDs, all distinct.
- 2021: 20,062 nonempty IDs, all distinct.
- 2022: 20,566 nonempty IDs, all distinct.
- 2023: 23,841 nonempty rows; 22,139 distinct IDs; 1,641 repeated-ID groups and 1,702 excess rows. Every repeated-ID group contains different raw source records. The audit output stores bounded example IDs and source record ordinals; complete counts are retained.
- 2024: 23,952 nonempty IDs, all distinct.
- No `ACC_CODE` value was repeated across different year files.
- The audit found 62 exact raw-record signature groups with 21,112 excess rows; the large excess is dominated by the retained all-empty 2019 records. Repeated feature signatures and exact rows are diagnostic only, not permission to deduplicate.

The 2023 repeat pattern could represent multiple distinct source observations sharing a code or a source-system issue; this evidence does not resolve the event semantics. No record was deduplicated. `source_row_id` uniquely locates a source row for provenance and must not be used as a substitute accident-event key in scientific claims.

## 8. Output artifact and fingerprints

Artifact:

```text
data/canonical/source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__trams-canonical-preserve-v1-0dab0e1479f9-53fdad77/
```

An earlier S16 run produced `data/canonical/source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__trams-canonical-preserve-v1-e7267d635027c919/` under the prior schema-config fingerprint `e7267d635027c919...`; it also passed source row-count validation. After adding explicit row-quality flags and record-numbered ID audit evidence, the final schema fingerprint changed to `0dab0e1479f9...` and a distinct final artifact was written. The earlier version was retained without modification or deletion; use the final `0dab...` artifact as the S16 output documented here.

`artifact_manifest.json` records source ID and six file fingerprints, schema ID/version and config fingerprint, ingestion source-code fingerprint, parser ID, runtime versions, counts, validation checks, output paths, byte sizes, and SHA-256 fingerprints. It reports `VERIFIED` for row accounting and Spark Parquet read-back parity; this status does not assert event identity or historical-paper equivalence.

| Output | Bytes | SHA-256 |
|---|---:|---|
| `canonical_records/part-00000-75b8134f-b3ef-4f03-8565-1960f87bb2a7-c000.snappy.parquet` | 3,083 | `5ff5bcef482c279600622d4b3d6131f18953c5b7c6da82c6447145478a644086` |
| `canonical_records/part-00001-75b8134f-b3ef-4f03-8565-1960f87bb2a7-c000.snappy.parquet` | 14,981,944 | `f0f2734c3e8958e49ac71fb8ba8df731af265d32e9348c801ababe13b196f2aa` |
| `canonical_records/part-00002-75b8134f-b3ef-4f03-8565-1960f87bb2a7-c000.snappy.parquet` | 7,920,524 | `c7be2a9fb666eb71a50868c64d9686300b63e185d9146c979c8de9969e310d7e` |
| `canonical_records/part-00003-75b8134f-b3ef-4f03-8565-1960f87bb2a7-c000.snappy.parquet` | 24,808,895 | `822a0d12933af70726316fdd14f3c2339663cc542370a8fe9b34b311925e6bf6` |
| `quality_report.json` | 9,325 | `9d0d0630375782b2aa4ec9408159f91444f18105887157aadb066a1fa690dbb6` |
| `event_identity_audit.json` | 327,902 | `d313a10836079185cb6724263ad20118c647fc2379f71064f1959ac78cee5f82` |

Spark read-back returned 149,906 rows and the six per-year counts above. Artifact IDs are derived from source, schema-config, and implementation fingerprints; existing output directories are never overwritten. Spark-generated Parquet part filenames/bytes are fingerprinted as produced and are not claimed to be byte-identical across independent Spark executions.

## 9. Tests and validation

- Focused ingestion tests: **11 passed** (`unittest`); include stable IDs, year mappings, absent fields, repeated event IDs without deduplication, schema validation, BOM, row preservation, determinism, invalid mappings, and all-empty row flags.
- Full repository suite: **27 passed** (`unittest discover -s tests`).
- Python byte-compilation: passed.
- Six raw files were verified against the source manifest before and after canonicalization; manifest source ID and per-year Parquet read-back counts matched.
- No severity, category, one-hot, provincial filtering, SMOTE-Tomek, Apriori, or FP-Growth operation was run.
- `git diff --check`: passed.
- Raw source CSVs remained unchanged; no packages were installed; no commit/push or branch/remote mutation occurred.

## 10. Issues, causes, and resolutions

1. **2019 all-empty rows:** S15 profile showed unusually high missingness; direct streaming inspection found 21,052 fully empty logical records. They were preserved with a quality flag rather than dropped because no approved source/population rule authorizes exclusion.
2. **2023 duplicate `ACC_CODE`:** 1,641 IDs repeat across distinct raw rows. The source identifier is not a safe deduplication key in this file; records remain separate source observations and event identity is marked unresolved.
3. **2019 first-vehicle header spacing:** `รถคันที่ 1` and `รถคันที่1` differ. Similar label appearance is insufficient evidence of equivalent values, so the 2019 field is preserved raw and not mapped to the later canonical field.
4. **Spark socket restriction:** sandbox-local Spark could not open its localhost socket; approved rerun completed the required local Parquet operation. No software or project setting changed to bypass the restriction.

## 11. Remaining limitations and next step

- Original source download URLs/acquisition dates and historical author snapshot are unknown; current SHA-256 values identify only these local bytes.
- 2019 empty-row inclusion, 2023 repeated-code meaning, event identity, exact 2019/later aliases, source missing tokens, and paper-specific grouping semantics remain unresolved.
- The 2019 serious/minor injury and `ACC_CODE` fields are structurally absent; no zero-fill or inferred value was introduced.
- Parquet bytes are recorded for artifact integrity but stable byte-for-byte regeneration is not claimed for Spark's generated part files.
- Recommended next authorized implementation: **BDA-STEP-11 / S17 — provincial subset and Table I audit**. Its population accounting must explicitly show the 2019 empty rows and 2023 repeated IDs. Do not silently filter either class or claim the original population matches.

## 12. Final status

S16 canonical ingestion and structural validation are **VERIFIED within the scope stated above**. Event identity and historical-paper equivalence remain unresolved. No work beyond S16 is started.
