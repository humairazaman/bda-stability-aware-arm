# BDA-STEP-09 — S15 CSV Encoding, Schema and Year-Wise Profiling

## 1. Step ID, title, date and phase

- Operational ID: BDA-STEP-09 — CSV Encoding, Schema and Year-Wise Dataset Profiling.
- Master Guide: S15 — Profile CSV Encoding, Columns and Yearly Counts.
- Date: 16 November 2026 (Asia/Karachi session date; no command timestamps are claimed).
- Phase: source audit and read-only profiling; no preprocessing or research experiment.

## 2. Objective

Implement a reusable streaming CSV profiler, verify it against synthetic fixtures, and generate source-fingerprinted annual and cross-year profile reports for the six immutable Thailand TRAMS CSV files.

## 3. Initial conditions and dependencies

- Repository: `/home/humaira/projects/bda_stability_aware_arm`; current branch `master`; HEAD `9c747e6ebeb49abfc363c37dab8002ef761d1e5e`.
- Existing working tree contained prior uncommitted/untracked documentation and STEP-08 code; these were not modified beyond the authorized progress tracker update.
- Existing interpreter: `.venv/bin/python`, Python 3.12.3. No package installation or lock/configuration change occurred.
- Source manifest was loaded and verified with `bda_arm.shared.artifacts`; expected source ID `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45` matched before profiling.
- The profiling CLI also inventories the raw directory through the existing provenance utility before and after parsing, rejecting missing/unexpected files or a changed source ID.
- Master Guide S15 and S16 were reviewed. S16 canonicalization was not started.
- Relevant inputs included AGENTS.md, PROGRESS.md, IMPLEMENTATION_PROTOCOL.md, DECISION_LOG.md, PAPER_ANALYSIS.md, environment config, requirements lock, STEP-08 artifact module/tests/log, and Master Guide sections S15–S16.

## 4. Commands and actions performed

Read-only context and state checks included `cat`/`sed` on the required project documents and modules; `git status --short --branch`, `git rev-parse HEAD`, and `git remote -v`; and strict source manifest loading/verification using the existing utility. The verified manifest contents were:

| Year | Bytes | SHA-256 |
|---:|---:|---|
| 2019 | 9186050 | `6c91ec98dc101ed6f9bf6899242db2d256e3a4a971d540033b14985838060988` |
| 2020 | 11039682 | `b6511b50ae27eda5414267f366d39016948ea95290e5274e41823441f3546d3c` |
| 2021 | 10379365 | `044f8ae0a918ec25139bef24257fe274fd17d9bfab2512c0780a7a4bbf5d50f0` |
| 2022 | 10567379 | `6f7c543a302906925e32fbf6b8da5d2b1920266489ae1c978fd9887d63c4698e` |
| 2023 | 12093622 | `4d6dbfa4b8e1f4dd476d81062a01c10a858b7acd174fef20cb18f29ad2fbbd55` |
| 2024 | 11260816 | `2ca1e832a4fa8d29ef6adfe52623a9b447a7f0b12e61e6e7e795a1b6e4be4a10` |

Implementation and validation commands:

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test_dataset_profile.py' -v
PYTHONPATH=src .venv/bin/python -m bda_arm.shared.dataset_profile --manifest artifacts/manifests/raw_sources.json --output-root results/dataset_profile
PYTHONPATH=src .venv/bin/python -m bda_arm.shared.dataset_profile --manifest artifacts/manifests/raw_sources.json --output-root results/dataset_profile
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -v
PYTHONPATH=src .venv/bin/python - <<'PY'
from bda_arm.shared.artifacts import load_manifest, verify_manifest_sources
verify_manifest_sources(load_manifest('artifacts/manifests/raw_sources.json'))
print('all source fingerprints verified')
PY
git diff --check
git status --short --branch
```

The source profiler hashes in chunks, verifies the exact directory inventory, parses one annual file at a time, and re-verifies source files and directory identity after all files are profiled. It uses strict UTF-8 (or strict `utf-8-sig` when the BOM is present), `csv.reader` with `newline=""` and strict quoting, and bounded delimiter sampling. It does not infer source data types or retain row values.

## 5. Files created or modified

- Created `src/bda_arm/shared/dataset_profile.py` with a reusable API, deterministic cross-year schema comparison, source-fingerprint checks, deterministic report writer, and CLI.
- Created `tests/test_dataset_profile.py` with ten small synthetic test cases.
- Created `docs/DATA_DICTIONARY.md` with observed source fields and explicit future-canonicalization boundaries.
- Created `docs/implementation_logs/BDA-STEP-09_CSV_PROFILING.md`.
- Updated `docs/PROGRESS.md` to record S15 completion and its evidence.
- Generated ignored outputs under `results/dataset_profile/<source_id>/`: `yearly_profile.csv`, `column_profile.csv`, `cross_year_schema.json`, and `profiling_summary.json`.

No other tracked/untracked source or documentation file was intentionally edited. No raw CSV, manifest, environment, lock, research algorithm, or Master Guide file was changed.

## 6. Encoding, dialect and schema findings

All six files have a UTF-8 BOM and fully decode under strict `utf-8-sig`; no fallback encoding or replacement characters were used. All six use comma delimiters. The first logical record was used as the header; original Thai names/order were retained. All files have unique, nonempty headers. Strict CSV parsing found no malformed quoting, unequal field counts, or multiline quoted data records. Physical line counts and logical record counts are reported independently.

Thirteen exact header names are common to all six years. The 2019 file has 19 columns, versus 38 in each 2020–2024 file. The later files share a consistent set/order. The common-field relative order in 2019 differs from the later files. One possible normalized-name match is `รถคันที่ 1` (2019) and `รถคันที่1` (2020–2024); it is explicitly flagged for manual semantic validation. Other legacy/new labels remain unmatched pending source documentation.

## 7. Year-wise record profile and source quality

| Year | Parsed data records | Columns | Physical lines | Missing/empty cells | Absent cells | Nonempty cells | Malformed-width rows | Status |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2019 | 40,246 | 19 | 40,247 | 401,827 | 0 | 362,847 | 0 | VERIFIED |
| 2020 | 21,239 | 38 | 21,240 | 3,502 | 0 | 803,580 | 0 | VERIFIED |
| 2021 | 20,062 | 38 | 20,063 | 3,876 | 0 | 758,480 | 0 | VERIFIED |
| 2022 | 20,566 | 38 | 20,567 | 5,940 | 0 | 775,568 | 0 | VERIFIED |
| 2023 | 23,841 | 38 | 23,842 | 4,920 | 0 | 901,038 | 0 | VERIFIED |
| 2024 | 23,952 | 38 | 23,953 | 26,229 | 0 | 883,947 | 0 | VERIFIED |
| **Total** | **149,906** | — | — | **446,294** | **0** | **4,485,460** | **0** | **VERIFIED** |

Missing/empty counts include zero-length parsed fields and absent fields; absent cells are also separately shown. Whitespace-only fields are measured separately and are not classified as missing. Per-column counts are available in the generated `column_profile.csv`. The unusually high 2019 empty-field total co-occurs with its smaller legacy schema and must be reviewed field-by-field before any canonicalization; it is not corrected or interpreted here.

## 8. Comparison with published paper

The paper reports 129,033 national source records and 37 source attributes. Local unfiltered files parse to 149,906 logical data records (**+20,873**); observed header counts are 19 for 2019 and 38 for every later year. The local six-file profile does not prove identical source snapshot, event-year population, record unit, or attribute definition. The paper's 24,037 selected three-province records are not compared as if they were the same population. No filtering or count-forcing was performed.

## 9. Issues, root causes and resolutions

During fixture validation, the standard-library delimiter sniffer could not infer a delimiter from very short samples with inconsistent-width records; a bounded, strict parsed-header fallback was added and refuses tied/one-column ambiguity. The initial 128 KiB sample ended midway through a valid multibyte Thai character; sample decoding was changed to use an incremental strict decoder, while full-file parsing still uses strict decoding. A missingness fixture expectation was corrected to match the declared rule that whitespace-only values are counted separately. An exact-directory inventory check initially recomputed a different source ID because the manifest's identity includes relative path spelling; the inventory now uses the manifest-relative directory after verifying that it resolves to the recorded absolute source locations. Final tests and source profiling then passed. No actual source file required an encoding fallback or malformed-row recovery.

## 10. Validation and supporting evidence

- All six manifest source hashes and byte sizes matched before and after profiling; source ID stayed unchanged.
- Six files were parsed completely with strict decoding and CSV parsing; no rows were silently skipped.
- Ten profiling tests passed, covering valid CSV, UTF-8 BOM, quoted commas, multiline quoted field, empty/missing values, duplicate/empty headers, unequal widths, invalid encoding, schema differences, and logical record counting.
- Full unit suite, including STEP-08 source-manifest tests: **16 tests passed**, exit status 0.
- Profile outputs were generated twice with unchanged source bytes; the second run completed and byte-identical content was accepted for identical outputs.
- All generated metadata reports the source ID, source fingerprints, parser configuration and validation status.
- An independent output consistency check verified six yearly rows, 209 per-column rows, summed record counts of 149,906, 13 common names, and the +20,873 paper-total difference.
- `git diff --check`: passed with exit status 0 and no output.
- Final `git status --short --branch` showed `master...origin/master`, modified `docs/PROGRESS.md`, and the existing untracked project files plus the authorized new documentation/code; no commit or push occurred.
- Raw source files were opened read-only; no source write, package installation, Spark, preprocessing or research algorithm execution occurred.

## 11. Remaining limitations and blockers

- Source URLs, acquisition dates and identity with the paper's historical snapshot remain `UNKNOWN`.
- The local total and header-width pattern differ from reported paper totals/attributes; reasons are not established by this profiling step.
- The 2019 and 2020–2024 schemas differ substantially; likely field aliases and semantics require codebook/metadata review before S16 canonical schema decisions.
- Missing-value tokens, date semantics, types, duplicate event IDs, province names, severity meaning and row unit were not investigated or transformed.
- A passing structural parser profile does not establish scientific equivalence or paper reproduction.

## 12. Final status

BDA-STEP-09 / S15 is VERIFIED for strict encoding, parser structure, logical record counts, empty-field counts and cross-year header comparison for the fingerprinted six-file snapshot. This status does not verify field semantics, canonicalization, source equivalence to the paper, or later scientific methods.

## 13. Next recommended step

BDA-STEP-10 / Master Guide S16 — inspect profile and source metadata, then define a versioned canonical schema and event identity with explicit source-year mappings and reject/quarantine rules. Do not begin it automatically as part of this step.
