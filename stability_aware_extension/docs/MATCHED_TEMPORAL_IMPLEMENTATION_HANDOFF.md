# Matched Temporal Validation — Owner Execution Handoff

## Historical preparation status — superseded

At preparation time, code and configuration were `AWAITING USER EXECUTION`. The owner subsequently executed the matched-window workflow. The verified run and actual findings are recorded in the closeout section below; the preparation-era expected counts remain clearly labeled as gates, not as original results.

## Frozen design

The workflow reuses the verified 2025 Experiment A and 2026 Experiment B eligible transaction exports, the primary four-method K=25 selection lock, and the verified spatial classifications from Experiment C. It does not modify or overwrite those runs. Thresholds, evidence floors, selection methods, lambda, and locked rule IDs remain frozen.

The exact occurrence-date window is January 1 through October 31 for 2025 and 2026. A pooled historical reference is computed from existing STEP-11 item transactions for 2020–2024 using exact calendar-month tokens 1–10. Historical rows with zero or multiple month tokens are excluded from this matched reference and counted in the audit. The 2026 cohort remains labeled `PARTIAL_YTD_JAN_OCT_2026`; equal calendar windows do not establish that its source was acquired prospectively or that the source has a known cutoff timestamp.

The prior verified spatial state is reused unchanged. The temporal axis is classified across historical pooled Jan–Oct, 2025 Jan–Oct, and 2026 Jan–Oct: all periods must meet antecedent count ≥20, joint count ≥5, support ≥0.002, defined confidence/lift, and lift >1; confidence range must be ≤0.10 (inclusive) for temporal stability. Adequate evidence that fails a stability criterion is `UNSTABLE`. Missing, undefined, or below-floor evidence remains `INSUFFICIENT_EVIDENCE`. No significance claim is made from three folds.

## Expected matched populations

These counts are pre-execution gates from the existing verified eligible transaction artifacts, filtered by the stated date window:

| Period | Total | Bangkok | Chonburi | Nakhon Ratchasima |
|---|---:|---:|---:|---:|
| 2025 Jan–Oct | 4,282 | 2,115 | 1,233 | 934 |
| 2026 Jan–Oct | 3,854 | 1,915 | 1,078 | 861 |

Historical 2020–2024 pooled Jan–Oct count is intentionally computed and reported at owner execution from STEP-11 Parquet; it is not assumed here.

## Files created or changed

- `configs/matched_temporal_v1.json` — immutable input IDs and hashes, matched windows, expected 2025/2026 populations, frozen evidence and stability thresholds, bounded Spark settings, and a new output root.
- `src/stability_aware_extension/matched_temporal.py` — validates input run manifests and indexed artifact hashes; checks lock lineage and exact K_eff rule membership; filters 2025/2026 only in memory; selects historical STEP-11 rows with exactly one Jan–Oct calendar-month token; recomputes contingency metrics and retention for the 190 locked fold-rule union; joins frozen spatial states; writes versioned outputs and fingerprints.
- `tests/test_matched_temporal.py` — tests inclusive date filtering, matched-month coverage, frozen lock shape, metric arithmetic, temporal stability, quadrant assignment, and insufficient-evidence behavior.
- `docs/MATCHED_TEMPORAL_IMPLEMENTATION_HANDOFF.md` — this execution contract.
- `EXTENSION_MASTER_PROGRESS.docx` — append-only status update; a pre-edit backup is stored under `results/progress_history/`.

## Expected outputs

New run directory: `stability_aware_extension/results/temporal/matched_2025_2026/<run_id>/`

- `run_manifest.json`
- `matched_window_audit.json`
- `matched_period_population.csv`
- `matched_rule_metrics.csv`
- `matched_rule_comparison_2025_2026.csv`
- `matched_method_summary.csv`
- `matched_method_rule_comparison.csv`
- `spatial_temporal_classifications.csv`
- `quadrant_counts_by_fold_severity.csv`
- `quadrant_membership_counts_by_fold_method_severity.csv`
- `insufficient_evidence.csv`
- `matched_temporal_confidence_2025_2026.png`
- `matched_method_retention.png`
- `matched_spatial_temporal_quadrants.png`

The run manifest fingerprints every output except itself, pins every upstream run and manifest, and records input/window/validation metadata. It refuses to overwrite an existing run directory.

## PASS indicators

The owner command should finish with `STATUS=PASS`, `MATCHED_2025_ROWS=4282`, `MATCHED_2026_ROWS=3854`, `RULES=190`, three figures, and an output path under the new matched-window root. A PASS indicates data lineage, locked-rule, row-accounting, date-window, metric-contingency, and output fingerprint checks passed; it does not imply statistical significance or verified 2026 prospective acquisition.

On failure, preserve the terminal error and do not share a partial run as complete. Share the complete new run directory’s `run_manifest.json`, `matched_window_audit.json`, all CSV files, and the three PNG files for review.

## Resource and execution notes

Before Spark starts, the owner command checks available RAM and free disk against the config gates (2.5 GiB RAM and 1 GiB disk by default). The historical STEP-11 Parquet is then read sequentially with `local[2]`, 2 GiB driver memory, four shuffle partitions, and a 12,000-row driver cap. It is iterated rather than collected as a Spark DataFrame. Only compact rule and transaction records are scored in Python. No raw CSVs are read, no Spark extension mining is repeated, no package is installed, and no A/B/C result is rewritten.

## Matched-window execution closeout — 29 November 2026

**Status: VERIFIED.** Owner execution returned `STATUS=PASS`, run ID `matched-temporal-v1-c68682b184b2-inputs-b73ba1e0fb-cfg-ddf7be74d8-code-5b57751d33`, 4,282 eligible 2025 Jan–Oct rows, 3,854 eligible 2026 Jan–Oct rows, 190 frozen rules, 124 classified rules, 66 insufficient-evidence rules, and three figures. The first run attempt failed with `KeyError: 'classification'`; the code was corrected and the subsequent run succeeded. The verified `run_manifest.json`, window audit, CSV outputs, and three figures passed final closeout integrity checks. See `docs/FINAL_PROJECT_CLOSEOUT.md` for quadrant totals and limitations. No thresholds, evidence floors, or rule selections were retuned.
