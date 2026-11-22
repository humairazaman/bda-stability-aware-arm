# BDA-EXT-STEP-02 — Input Audit Handoff

**Status: CODE CREATED; AWAITING USER EXECUTION.** No Python module, test, or Spark job has been executed for this step.

## Scope

Validate and prepare deterministic leave-one-region-out fold manifests from the existing BDA-STEP-11 unresampled item arrays. The audit reuses the existing source and STEP-11 manifests, schemas, categorical records, vocabulary, and transaction artifacts. It does not rebuild any source or intermediate dataset.

## Files created

- `configs/extension_input_v1.json` pins the source ID, STEP-11 artifact ID and paths, expected 10,656 eligible rows, regional counts, three folds, resource limits, and extension result root.
- `src/stability_aware_extension/input_audit.py` verifies source and artifact fingerprints, Parquet schemas, transaction constraints, row-ID parity, regional/class/year counts, missing-factor summaries, event-ID duplication and cross-region leakage, and fold disjointness. It writes JSON and CSV results under a new versioned extension run directory.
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
