# BDA-EXT-TEMP-STEP-02B — 2025 Temporal Validation Handoff

**Historical preparation status (superseded): CODE READY / AWAITING USER EXECUTION.** The original counts below were preflight gates, not scoring results. Experiment A was subsequently owner-executed, finalized, and verified; see the closeout entry at the end of this handoff and `docs/FINAL_PROJECT_CLOSEOUT.md`.

## Verified preflight

- Source: `data/raw/trams_2019_2024/accident2025.csv`; 23,715 parsed data records, 38 unique headers, 11,984,469 bytes, SHA-256 `b163fa91170fa7df76b8d71b4eb629ff7ca4ef220bea6c3660e244fbe7e5616d`.
- Its exact header names and order match the 2024 file (38 fields); the implementation checks all 2020–2024 headers at runtime and fails if they are not identical.
- `วันที่เกิดเหตุ` uses numeric Excel serial day values in the inspected 2025 source. The adapter converts integral serials from the Excel-compatible `1899-12-30` origin and rejects fractional, invalid, or out-of-year dates. It does not change the shared STEP-11 parser.
- Target-province eligible rows before scoring: Bangkok 2,544; Chonburi 1,513; Nakhon Ratchasima 1,121; total 5,178. The source has 2,865, 1,513 and 1,121 raw target-province rows respectively. Runtime must reproduce the pinned totals exactly.
- A read-only exact-string `ACC_CODE` scan found zero overlaps in the eligible target provinces against the 107,958 distinct IDs found in 2020–2024. This is not proof that `ACC_CODE` is a globally stable event identity. Any newly observed target overlap blocks scoring pending review; no row is deduplicated. 2019 has no `ACC_CODE` field and is still fingerprint-checked.
- Frozen source mapping uses the exact 2020–2024 headers, the existing province aliases, `map_raw_category`, `parse_time_bin`, and `classify_severity`. Severity remains an independent event-level label. No missing injury value is imputed.

## Files

- `configs/temporal_2025_v1.json`: pins source, historical source ID, STEP-11 artifact, main selection/evaluation runs, expected pre-scoring counts, date adapter, exact overlap gate, metrics, resource gates, and versioned output root.
- `src/stability_aware_extension/temporal_2025.py`: validates provenance/schema/locks, streams raw rows, builds a separate eligible token view, performs overlap and row-accounting audits, scores only the frozen locked rules, compares rule and method metrics with same-fold historical holdout results, and writes hashed outputs/figures.
- `tests/test_temporal_2025.py`: eight synthetic tests cover Excel dates, source-row IDs, shared token construction, missing-value exclusions, count gates, exact metrics/evidence floors, exact-ID overlap reporting and canonical lock membership.
- `docs/TEMPORAL_2025_IMPLEMENTATION_HANDOFF.md`: this owner execution record.
- `EXTENSION_MASTER_PROGRESS.docx`: append-only status update; a timestamped backup is kept under `results/progress_history/`.

## Locked method and safety behavior

Selection uses only the main K=25 lock (`selection-discovery-selection-v1-c68682b184b2-cfg-8f3cbda0db-code-09bab3e1e2`). No threshold, lambda, candidate, ranking, or evidence-floor tuning occurs. All four-method and three-ranker locked lists are evaluated on their corresponding held-out province. Support, confidence, and lift use integer antecedent/consequent/joint counts. Retention uses the frozen `a>=20`, `j>=5`, `support>=0.002`, `lift>1` gate. The evaluation stays descriptive.

Execution is one sequential Python process: standard-library CSV streaming plus at most the 5,178 eligible rows and compact locked-rule results in memory. It requires at least 3 GiB available memory and 5 GiB free disk. No Spark job, dependency installation, or raw-source write is part of the command.

## Owner command and output contract

From the project root:

```bash
PYTHONPATH=stability_aware_extension/src:src .venv/bin/python -m stability_aware_extension.temporal_2025
```

Expected on success: `STATUS=PASS`, a `RUN_ID`, an `OUTPUT_DIR`, eligible counts exactly `BANGKOK=2544, CHONBURI=1513, NAKHON_RATCHASIMA=1121`, and counts for rule and method summary rows. A failed provenance, schema, header, lock, resource, row-accounting, or overlap gate reports `STATUS=FAIL` and does not claim a validated result.

Expected versioned outputs include `run_manifest.json`, `schema_coverage_audit.json`, `transactions_2025_eligible.csv`, `rule_metrics_2025.csv`, `method_summary_2025.csv`, `severity_summary_2025.csv`, `historical_vs_2025.csv`, `method_comparison_historical_vs_2025.csv`, and PNG figures for regional retention, historical-vs-2025 retention, and monthly eligible volume. The manifest records SHA-256 and byte size for each output and the exact source/STEP-11/lock lineage.

## Validation performed in this coding turn

- Eight synthetic tests passed: `PYTHONPATH=stability_aware_extension/src:src .venv/bin/pytest -q stability_aware_extension/tests/test_temporal_2025.py`.
- `py_compile` passed for the new module and test file.
- At the time this handoff was first written, Experiment A had not been executed; the following closeout entry supersedes that status.

## Closeout status — Experiment A verified (29 November 2026)

Experiment A is **VERIFIED** for the frozen full-year 2025 temporal scoring scope. The owner first encountered an `IndexError: list index out of range`; a separate finalizer was then run without rerunning source scoring and returned `STATUS=PASS` and `FINALIZATION=PASS; NO_SOURCE_SCORING_RERUN`. The run ID is `temporal-2025-v1-b163fa91170f-cfg-c657ad93ba-code-82862e59f4`. Its `run_manifest.json` and indexed CSV/JSON/three figure outputs passed recorded size/hash checks. The verified eligible cohort was 5,178 records. Results used frozen historical rule locks; they do not authorize retuning and remain subject to the source/category limitations. See the final closeout for retention details and comparison boundaries.

## Remaining limitations

- `ACC_CODE` is only an exact-string overlap screen, not proof of event identity. Exact target overlap fails closed; cross-year IDs outside the evaluated three provinces are recorded for review but do not enter the scoring population.
- The work remains an independent reconstruction and inherits STEP-11 schema, categories, eligibility, and severity assumptions. It is not author-exact reproduction.
- The full-year 2025 occurrence coverage observed in preflight does not establish publisher snapshot completeness or acquisition provenance.
