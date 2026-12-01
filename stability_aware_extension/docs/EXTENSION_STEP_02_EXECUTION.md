# BDA-EXT-STEP-02 — Input Audit Handoff

**Historical initial status (superseded): CODE CREATED; AWAITING USER EXECUTION.** The original entry below preserves preparation-time state and owner failure attempts. The audit and tests were later executed successfully; see the final closeout entry at the end of this file.

## Scope

Validate and prepare deterministic leave-one-region-out fold manifests from the existing BDA-STEP-11 unresampled item arrays. The audit reuses the existing source and STEP-11 manifests, schemas, categorical records, vocabulary, and transaction artifacts. It does not rebuild any source or intermediate dataset.

## Files created

- `configs/extension_input_v1.json` pins the source ID, STEP-11 artifact ID and paths, expected 10,656 eligible rows, regional counts, three folds, resource limits, and extension result root.
- `src/stability_aware_extension/input_audit.py` verifies source and artifact fingerprints, Parquet schemas, transaction constraints, item-to-categorical row-ID subset membership, regional/class/year counts, missing-factor summaries, event-ID duplication and cross-region leakage, and fold disjointness. It writes JSON and CSV results under a new versioned extension run directory.
- `src/stability_aware_extension/__init__.py` defines the extension package.
- `tests/test_input_audit.py` contains small synthetic fold, token, row-identity and cross-region leakage checks. Test status is pending owner execution.
- This handoff records exact commands and expected outputs.

## Inputs and claims

- Source ID `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`.
- STEP-11 artifact ID `source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__paper-independent-identity-categories-v1-0dab0e14-e35791df-79e4fe83`.
- Existing item arrays: `data/transactions/<STEP-11 artifact>/items/`.
- Existing categorical audit records: `data/categorical/<STEP-11 artifact>/records/`.
- Previously recorded populations: Bangkok 5,112, Chonburi 3,140, and Nakhon Ratchasima 2,404, totaling 10,656.
- These are eligible source-event/source-record observations under the independent STEP-11 policy. The rules do not evaluate the 3,230 pre-2020 unclassified rows, 9,357 frozen month-parser exclusions, or 619 missing-vehicle exclusions.

The plan reads both item and categorical Parquet data, checks their source-row IDs and creates fold descriptions. It also rehashes the six raw sources and the indexed STEP-11 item/categorical outputs. Spark is used only for bounded aggregate checks. Python performs configuration handling, SHA-256 verification, JSON/CSV output, resource gates and synthetic unit validation.

## Commands for the project owner

Run these from the repository root, one command at a time.

```bash
PYTHONPATH=stability_aware_extension/src .venv/bin/python -m stability_aware_extension.input_audit
```

Expected output is a new directory below `stability_aware_extension/results/` with a run ID beginning `input-audit-regional-input-audit-v1-`. It should contain `input_validation.json`, `regional_counts.csv`, and `fold_manifest.csv`. A successful audit reports `PASS`, three disjoint folds, expected region counts, matching row-ID sets, and zero cross-region duplicate event IDs. Repeated event IDs within a single region are counted and reported. A changed source or artifact hash, wrong schema/count, invalid transaction, shared event ID across regions, or resource gate failure must not be treated as PASS.

After inspecting the audit output, run the small synthetic unit tests separately.

```bash
PYTHONPATH=stability_aware_extension/src .venv/bin/pytest -q stability_aware_extension/tests/test_input_audit.py
```

Expected result is five passing synthetic tests. This is a manual command for the owner. The test status remains unverified until actual terminal output is reviewed.

## Expected outputs and checks

- `input_validation.json`: config/source/artifact/vocabulary hashes, row counts, schemas, region/class/year summaries, missing-factor summary, duplicate-event summary, leakage checks, fold definitions, resource observations, and overall status.
- `regional_counts.csv`: region and severity counts from original unresampled records.
- `fold_manifest.csv`: deterministic discovery/holdout region membership and row totals for each of three folds.

Before reporting success, verify the JSON source/artifact IDs, output file list, all three regional denominators, class counts, and leakage summary. A `FAIL`, nonzero command exit, stack trace, or missing output is evidence to share, not a reason to start S35.

## User result handoff

Share the complete `input_validation.json`, `regional_counts.csv`, `fold_manifest.csv`, and the concise terminal output for each command. If either command fails, share the complete traceback and any JSON created before failure. Do not send raw CSV rows or personally identifying source content.

## Master progress document status

The requested master DOCX update could not be made in this turn. The user prohibited executing any code, and no connected Word document-control session or Word renderer is available. The current DOCX remains the STEP-01 PLANNING snapshot. This handoff provides the exact append text and must be incorporated into that same master after an approved non-executing document-edit path is available. No test or research result has been inserted into the DOCX.

## Unresolved conditions and next step

- Actual Spark Parquet reads and logical validation await the project owner's execution.
- Cross-region event identity must be zero to pass fold isolation. Existing repeated IDs within a region remain disclosed.
- A clean audit is a prerequisite for S35 but does not establish S32 novelty or resolve source-severity and eligibility limitations.
- No S35 mining, experiment, Spark run, test, dependency installation, commit, or push has occurred.

The next action is to run the first command and return its output for review.

## Owner attempt 1 — 25 November 2026

**Status: FAILED; targeted code correction prepared; rerun pending.** The owner ran the audit command. Spark initialized and loaded the item-array Parquet schema, then failed at the region-token leakage check with `DATATYPE_MISMATCH.BINARY_OP_DIFF_TYPES`. The expression combined a boolean region predicate with the integer result of `size(...)` before comparing that result to zero. The code now parenthesizes the size comparison before the boolean conjunction.

The supplied transcript shows the results directory remained empty. No JSON/CSV audit result exists, and no tests were shown as executed. Spark emitted incubator-vector, loopback hostname, and native-Hadoop-library warnings. Those did not cause the failure. The error occurred in query analysis at the region-token check.

The earlier row-count check incorrectly required the 20,632-row classifiable categorical dataset and its 10,656-row mining-eligible item-array subset to have equal counts and identical IDs. The STEP-11 manifest defines these as different nested populations. The audit now verifies both expected counts, checks that every item-array source-row ID exists in the categorical population, and reports the categorical rows outside the eligible transaction population (expected 9,976). These 9,976 rows are not treated as transactions.

Rerun only the audit command below. It is the same command as before.

```bash
PYTHONPATH=stability_aware_extension/src .venv/bin/python -m stability_aware_extension.input_audit
```

Historical instruction at the time of the initial failed attempt: if it passed, share outputs; otherwise share the traceback. S35 was then gated on this audit. The later successful audit, tests, and downstream mining are documented in the final execution status below.

## Final execution status — verified (29 November 2026)

The preparation-time and failure statements above preserve chronology and are superseded by the successful owner execution. The first attempt failed due to Spark boolean-expression precedence; the second failed because code incorrectly required parity between the 10,656 item transaction subset and 20,632 classifiable categorical rows. After correcting the population contract to validate the item rows as a subset, the owner ran `pytest -q stability_aware_extension/tests/test_input_audit.py`: **5 passed**. Subsequent FP-Growth runs consumed the audited folds and completed. See the run manifests and `EXTENSION_FINAL_HANDOFF.md` for current extension evidence.

## Owner attempt 2 — 25 November 2026

**Status: FAILED; population contract correction prepared; rerun pending.** The owner reran the command after the Spark boolean-precedence correction. Spark advanced past that query and failed at the row-count gate with `AuditError: Item/categorical row counts differ from the approved STEP-11 population`. The transcript contains no result files. The audit had incorrectly required equal sizes and full row-ID parity for two intentionally different STEP-11 outputs.

At that failure checkpoint, the approved configuration recorded 10,656 item-array transactions and 20,632 classifiable categorical rows. The code correction verified the item population as a subset of categorical source-row IDs and reported the additional categorical rows, without requiring categorical-only IDs to be empty. The sentence in the original attempt stating that this correction was not executed or tested describes only that point in time; the final successful audit and test evidence is recorded in the closeout section below.

## Owner audit attempt 3 — 25 November 2026

The owner supplied the corrected audit output. The final run ID is `input-audit-regional-input-audit-v1-0299dd07990e1e69` and JSON status is `PASS`. The audit recorded 10,656 item-array rows and 23,862 categorical rows, with 13,206 categorical rows outside the mining-eligible item population. All item IDs are present in the categorical source-row population.

Regional eligible records are Bangkok 5,112, Chonburi 3,140, and Nakhon Ratchasima 2,404. FATAL/MAJOR/MINOR counts are 102/104/4,906, 143/122/2,875, and 219/130/2,055 respectively. All three deterministic folds report PASS. The leakage summary reports zero cross-region duplicate event-ID groups, zero regional tokens in predictor items, and zero source-row ID cross-region leakage. The eligible item dataset contains 44 repeated event-ID groups with 47 excess rows, all within regions. These are reported without deduplication.

The audit rechecked source and STEP-11 artifact fingerprints. Resource readings were 3.548 GiB MemAvailable and 945.792 GiB free disk before Spark. No experiment or mining was performed. The Spark startup messages about loopback hostname, incubator vectors and native Hadoop library were warnings, not failures.

The JSON's missing-factor output is grouped by serialized `missing_factors_json` masks, not normalized into per-factor counts. It should not be described as a per-factor count table. The earlier 20,632/9,976 counts and second-attempt expected population were superseded by the inspected STEP-11 artifact and successful run: the verified categorical count is 23,862 and the categorical-only count is 13,206.

## Owner test result — 25 November 2026

The owner executed `PYTHONPATH=stability_aware_extension/src .venv/bin/pytest -q stability_aware_extension/tests/test_input_audit.py` and supplied the terminal result `5 passed in 0.04s`. This is direct evidence that all five synthetic tests passed in the owner's project environment. The supplied output contains no warnings, errors, or skipped tests.

## Step status and next gate

BDA-EXT-STEP-02 / Master Guide S33–S34 is **VERIFIED** for the implemented input and fold audit: the Spark audit reported PASS, all three deterministic regional folds passed, and the five synthetic tests passed. Verification is limited to those checks and populations. The grouped missing-factor mask output is not a per-factor missingness table, and within-region repeated event IDs remain disclosed rather than deduplicated.

The next plan gate is **S32 related-work and novelty verification**, which must be resolved before S35 Spark FP-Growth code is released. The approved extension plan expressly places S32 before S35 and states that approval is required before coding. No S35 code or Spark mining command is prepared in this handoff. After S32 is documented and reviewed, the project owner must authorize the next implementation step under the extension's manual-execution workflow.
