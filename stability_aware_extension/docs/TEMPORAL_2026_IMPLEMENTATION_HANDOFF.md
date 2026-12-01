# BDA-EXT-TEMP-STEP-03 — 2026 Partial-Year Temporal Validation Handoff

**Historical preparation status (superseded): CODE READY / AWAITING USER EXECUTION.** Experiment B was subsequently owner-executed and verified as a partial-year analysis; see the closeout entry at the end and `docs/FINAL_PROJECT_CLOSEOUT.md`.

## Frozen experiment design

Experiment B evaluates the unchanged main K=25 selections from the 2019–2024 discovery workflow on eligible 2026 records. It does not mine or select rules from 2026, alter thresholds, or change the selection lock. The result is a partial-year temporal validation view, not evidence of a truly prospective forecast: file occurrence dates cover 1 January–31 October 2026, but the acquisition date and source cutoff are unknown.

The owner instructed that verified 2025 scoring must not be rerun. Therefore the 2025 full-year rule results may appear beside the 2026 Jan–Oct results as a labeled reference, but the cross-temporal output marks the windows `NOT_COMPARABLE_2025_FULL_YEAR_VS_2026_JAN_OCT` and leaves all 2026-minus-2025 deltas null. A matched-month 2025 re-evaluation is not performed by this module.

The main frozen selection run is `selection-discovery-selection-v1-c68682b184b2-cfg-8f3cbda0db-code-09bab3e1e2`, with lock SHA-256 `f6462714537cd05fa8a50c2aa3d199a052fb5ce85901fceb9dac7dbb99734abb`. Historical holdout reference run: `evaluation-locked-holdout-evaluation-v1-c68682b184b2-cfg-52402b3dc3-code-eae0eda74e`. The verified Experiment A run is `temporal-2025-v1-b163fa91170f-cfg-c657ad93ba-code-82862e59f4`, manifest SHA-256 `08e7f361663990715c2a839159ce296f6f64f1bed92445de7bb7841a905f1cb9`.

## Source and preflight expectations

- Source: `data/raw/trams_2019_2024/accident2026.csv`, 18,448 parsed records, 10,098,288 bytes, SHA-256 `42cdd12055c5a1f26b965ec5dda3bf0d43684ecd1a21c3e976836d9a1a89d232`.
- Encoding: strict UTF-8 with BOM handling. Expected schema is the pinned 38-column header in `configs/temporal_2026_v1.json`; source fields are not rewritten.
- Occurrence dates: observed `D/M/YYYY`, 2026-01-01 through 2026-10-31. This is labeled `PARTIAL_YTD_JAN_OCT_2026`; acquisition date and source cutoff remain `UNKNOWN`.
- Expected eligible records before rule scoring: Bangkok 1,915; Chonburi 1,078; Nakhon Ratchasima 861; total 3,854.
- Expected event-level severity counts: Bangkok FATAL 42 / MAJOR 41 / MINOR 1,832; Chonburi 45 / 30 / 1,003; Nakhon Ratchasima 64 / 47 / 750.
- Expected raw target-region rows: Bangkok 2,228; Chonburi 1,080; Nakhon Ratchasima 861. The preflight records 315 exclusions for a missing required vehicle field. Runtime validates full parsed-row accounting and each pinned population.
- `ACC_CODE` is absent from the 2026 source schema. Historical event-ID overlap is therefore `NOT_TESTABLE_NO_SOURCE_EVENT_ID`; a deterministic source-row hash is provenance only and is not treated as an event identifier. No deduplication occurs.

## Reuse and thin adapter

The implementation reuses the shared severity classifier, time binning and category-token mapping from `src/bda_arm/shared/preprocessing.py`; it reuses the validated historical source, STEP-11 vocabulary, frozen selection audit/lock, historical evaluation, and Experiment A final manifest. New code is limited to the 2026 source schema/date adapter, source-row provenance, partial-year audit, rule scoring with the frozen method, comparisons, and report figures. It uses one sequential Python process and does not start Spark or install packages. The 2026 location field `บริเวณที่เกิดเหตุ/ลักษณะทาง` maps to the existing location factor; `บริเวณที่เกิดเหตุอื่น` is retained in the schema audit and is not concatenated. The differently named collision field maps to the existing collision factor without changing source values.

## Files created

- `configs/temporal_2026_v1.json` — source fingerprint, exact header/column adapters, expected cohort and severity counts, coverage caveat, frozen run lineage, metric floors, resource gates, and output root.
- `src/stability_aware_extension/temporal_2026.py` — fail-closed source/config/manifest checks; streaming CSV parser; event-severity, date, schema, row-accounting, and vocabulary audit; application of all frozen selected rule IDs; historical and 2025 comparisons; three figures; output SHA-256 manifest.
- `tests/test_temporal_2026.py` — five synthetic unit tests for date parsing, schema adapter behavior, source-row provenance, missing event-ID semantics, no-imputation exclusions, and frozen coverage config.
- `docs/TEMPORAL_2026_IMPLEMENTATION_HANDOFF.md` — execution contract and evidence record.

## Owner command and expected outputs

Run once from the repository root:

```bash
PYTHONPATH=stability_aware_extension/src:src .venv/bin/python -m stability_aware_extension.temporal_2026
```

Success prints `STATUS=PASS`, `COVERAGE=PARTIAL_YTD_JAN_OCT_2026`, `ELIGIBLE_ROWS=3854`, `EVENT_OVERLAP=NOT_TESTABLE_NO_ACC_CODE`, and `PROSPECTIVE_STATUS=NOT_VERIFIABLE_FROM_FILE_METADATA`. It creates one fingerprinted directory below `stability_aware_extension/results/temporal/2026/` containing `run_manifest.json`, `schema_coverage_audit.json`, `transactions_2026_eligible.csv`, `rule_metrics_2026.csv`, `method_summary_2026.csv`, `severity_summary_2026.csv`, `historical_vs_2026.csv`, `cross_temporal_2025_2026.csv`, and three PNG figures. The last comparison is descriptive only because its calendar windows are unmatched. Existing run directories are never overwritten.

The owner should share the terminal output, `run_manifest.json`, `schema_coverage_audit.json`, the four metric/comparison CSVs, and any `STATUS=FAIL` traceback. Do not share the full transaction CSV unless needed to diagnose an integrity issue.

## Validation performed during code preparation

- `PYTHONPATH=stability_aware_extension/src:src .venv/bin/pytest -q stability_aware_extension/tests/test_temporal_2026.py` — 5 passed.
- `py_compile` — passed for the new module and test file.
- JSON configuration parse and `git diff --check` — passed.
- No 2026 end-to-end experiment, source scoring, rule evaluation, or figure generation was run by the coding agent.

## Limitations and gates

The supplied file supports partial-year occurrence-time evaluation only. Without acquisition/cutoff metadata, temporal ordering relative to model/selection freeze cannot be established. Without an event identifier, cross-year event leakage cannot be ruled out. The work remains a descriptive independent reconstruction and inherits the existing source, category, severity, and eligibility assumptions; it is not author-exact reproduction. At the time this handoff was written, Experiment C had not started.

## Closeout status — Experiment B verified (29 November 2026)

Experiment B is **VERIFIED** for the available cohort and must remain labeled `PARTIAL_YTD_JAN_OCT_2026`, not full-year. The owner run returned `STATUS=PASS`, 3,854 eligible rows, 190 rule rows, 21 method rows, and three figures. The historical K=25 rule locks remained fixed. Prospective timing is **not independently verified** from the available acquisition/cutoff metadata, and event overlap is not testable because the 2026 source lacks `ACC_CODE`. This is a bounded temporal validation, not proof of prospective external validation.
