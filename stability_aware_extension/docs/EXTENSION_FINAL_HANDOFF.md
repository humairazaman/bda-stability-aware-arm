# Stability-Aware Extension — Final Implementation Handoff

**Operational step:** BDA-EXT-STEP-11 — S44 handoff  
**Date:** 26 November 2026  
**Status:** IMPLEMENTED AND OWNER-EXECUTED THROUGH S43; handoff documentation complete.  
**Repository:** `/home/humaira/projects/bda_stability_aware_arm`  
**Source ID:** `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`

## Executive Summary

The extension reuses the Paper 1 STEP-11 unresampled transactions and existing provenance, category, severity, and source-row identity artifacts. It implements discovery-only Spark FP-Growth, regional association metrics, stability-aware and baseline selectors, locked leave-one-region-out evaluation, descriptive comparisons, figures, and a bounded logical repeatability audit. No raw CSV was copied into the extension workspace, and no Paper 1 experiment was rerun.

The primary selectors retained 21/25, 15/25, and 16/25 stability-ranked rules across the Bangkok, Chonburi, and Nakhon Ratchasima holdouts. Pooled-confidence retained 21/25, 15/25, and 15/25. The equal-fold means are 0.6933 and 0.6800, respectively; stability-minus-pooled-confidence differences are 0.00, 0.00, and 0.04. With only three overlapping internal holdouts on provinces already examined in Paper 1, these results are descriptive and do not establish statistical significance, external validity, causality, or algorithmic novelty.

## Verified Research Population and Provenance

- Raw source ID: `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`.
- STEP-11 artifact: `source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__paper-independent-identity-categories-v1-0dab0e14-e35791df-79e4fe83`.
- Primary extension population: 10,656 unresampled transactions: Bangkok 5,112; Chonburi 3,140; Nakhon Ratchasima 2,404.
- Candidate mining support: 0.01; four FP-Growth partitions; local Spark execution, `local[2]`, 2g driver heap.
- Selection budget: K=25; stability score `mean discovery confidence − 0.5 × confidence range`; primary discovery evidence and lift gates follow `EXTENSION_METHOD_SPECIFICATION.md`.
- The population is conditional on inherited Paper 1 independent severity labels and STEP-11 eligibility. It is not equivalent to the original paper's affected-person counts.

## Operational-to-Guide Crosswalk

| Operational step | Master Guide | Final state | Evidence |
|---|---|---|---|
| BDA-EXT-STEP-01 | Extension planning | COMPLETED | `docs/EXTENSION_IMPLEMENTATION_PLAN.md`, `docs/EXTENSION_METHOD_SPECIFICATION.md`, initial master DOCX |
| BDA-EXT-STEP-02 | S33–S34 | VERIFIED | Input audit and fold manifest; owner-reported tests: 5 passed |
| BDA-EXT-STEP-03 | S32 | COMPLETED, bounded targeted screen | `docs/RELATED_WORK.md`; no priority or first-ever novelty claim |
| BDA-EXT-STEP-04 | S35 | VERIFIED | All three folds; 6 owner-run tests passed; discovery-only itemsets and severity candidates |
| BDA-EXT-STEP-04 | S36 | COVERED BY REUSE | Stable rule IDs, sorted predictor antecedents, one severity consequent are produced and tested by S35; no duplicate candidate module |
| BDA-EXT-STEP-05 | S37 | VERIFIED | Regional metrics for both discovery regions; 7 owner-run tests passed |
| BDA-EXT-STEP-06 | S38–S39 | VERIFIED | Locked stability and baseline selections; 6 owner-run tests passed |
| BDA-EXT-STEP-07 | S40 | VERIFIED | Locked holdout evaluation; 6 owner-run tests passed |
| BDA-EXT-STEP-08 | S41 | VERIFIED, sensitivity-limited | Locked comparisons and K=10 prefix diagnostic; 3 owner-run tests passed |
| BDA-EXT-STEP-09 | S42 | VERIFIED | Report, five valid SVG files and summary; 1 owner-run test passed |
| BDA-EXT-STEP-10 | S43 | VERIFIED | One-fold logical repeatability audit; 2 owner-run tests passed |
| BDA-EXT-STEP-11 | S44 | COMPLETED | This handoff and final master DOCX entry |

S33–S34 was executed before the bounded S32 review; this sequencing deviation is preserved in the extension progress history. BDA-EXT operational IDs remain separate from Master Guide S32–S44 identifiers.

## Pipeline and Main Findings

### Discovery FP-Growth and Regional Metrics

| Holdout fold | Discovery rows | Frequent itemsets | Severity candidates | Primary eligible pool | Holdout rows |
|---|---:|---:|---:|---:|---:|
| Bangkok | 5,544 | 6,773 | 1,422 | 675 | 5,112 |
| Chonburi | 7,516 | 6,517 | 1,352 | 525 | 3,140 |
| Nakhon Ratchasima | 8,252 | 6,758 | 1,364 | 639 | 2,404 |

S35 discovery filters were applied before FP-Growth. S37 computed support, confidence, lift, antecedent coverage, and contingency counts separately in the two discovery regions. No held-out rows entered candidate generation, regional discovery metrics, ranking, or selection.

### Locked Holdout Retention at K=25

| Holdout fold | Stability | Pooled confidence | Pooled lift | Confidence filter / support |
|---|---:|---:|---:|---:|
| Bangkok | 21/25 (0.84) | 21/25 (0.84) | 13/25 (0.52) | 15/25 (0.60) |
| Chonburi | 15/25 (0.60) | 15/25 (0.60) | 18/25 (0.72) | 25/25 (1.00) |
| Nakhon Ratchasima | 16/25 (0.64) | 15/25 (0.60) | 15/25 (0.60) | 18/25 (0.72) |

The mean paired stability-minus-pooled-confidence retention difference is 0.0133 over three folds. The confidence-filter baseline had higher equal-fold mean retention (0.7733) than stability (0.6933). These are descriptive comparisons; no significance test was run.

## Repeatability Evidence

S43 repeated the Bangkok holdout discovery fold at the original main support. Integer settings and counts matched the all-fold reference run. Canonical logical hashes matched exactly:

| Artifact | Records in both runs | Logical SHA-256 |
|---|---:|---|
| Frequent itemsets | 6,773 | `bba8e167bcbdf76316e5c1886c80f1ecfc19edb3f6573ab93279d0afec615e29` |
| Severity-rule candidates | 1,422 | `48d9b45dc02b101fb31f752fecbc356f88653527f5c1f918e55f33bbe1e3c177` |

The rerun took 101.116 seconds; pre-run MemAvailable was 3.186 GiB and free disk was 947.199 GiB. Peak process RSS was not measured. This establishes one-fold logical repeatability for the recorded local setup, not full-fold or distributed repeatability.

## Report and Figures

- Descriptive report: `docs/results/RESULTS_REPORT_analysis-results-analysis-v1-c68682b184b2-cfg-3211374c33-code-ca55873126.md`.
- Machine-readable summary and manifest: `results/analysis/analysis-results-analysis-v1-c68682b184b2-cfg-3211374c33-code-ca55873126/`.
- Five SVGs: `figures/analysis-results-analysis-v1-c68682b184b2-cfg-3211374c33-code-ca55873126/`.
- Persistent chronology, test outcomes, and backups: `EXTENSION_MASTER_PROGRESS.docx` and `results/progress_history/`.

The SVGs cover holdout retention, absolute discovery-to-holdout shifts, severity-wise retention, discovery stability versus minimum regional lift, and observed Spark runtime with pre-run available-memory readings.

## Limitations and Unrun Work at 26 November handoff snapshot

1. The S32 literature search was targeted, not systematic. No priority, first-ever, or algorithmic novelty claim is established.
2. All three provinces were previously examined in Paper 1; the rotating folds are internal geographic holdouts on a known snapshot, not external validation.
3. Results inherit STEP-11 eligibility and severity semantics, including unresolved Paper 1 mapping and source-snapshot issues.
4. Registered minSupport 0.005 and 0.02 mining universes were not run; K=50 was not locked or evaluated.
5. Lambda alternatives, doubled discovery evidence floor, and discovery-size-weighted ranking were not selected and evaluated. Creating new selector lists after seeing these holdout outcomes would be post-hoc; they remain NOT RUN.
6. K=10 is only a nested prefix diagnostic of the prelocked K=25 lists, not an independent model sensitivity.
7. No inferential statistics, bootstrap, causal analysis, Spark cluster scalability evaluation, or external validation was performed.
8. Peak process memory was not measured. Recorded available-memory readings are pre-run snapshots.

## Reproducibility Commands

These commands are historical owner-run commands from the verified workflow; do not rerun them unless a separate repeat is authorized.

```bash
PYTHONPATH=stability_aware_extension/src .venv/bin/python -m stability_aware_extension.spark_mining --all-folds --min-support 0.01
PYTHONPATH=stability_aware_extension/src .venv/bin/python -m stability_aware_extension.regional_metrics
PYTHONPATH=stability_aware_extension/src .venv/bin/python -m stability_aware_extension.selection
PYTHONPATH=stability_aware_extension/src .venv/bin/python -m stability_aware_extension.evaluation
PYTHONPATH=stability_aware_extension/src .venv/bin/python -m stability_aware_extension.comparison
PYTHONPATH=stability_aware_extension/src .venv/bin/python -m stability_aware_extension.analysis
PYTHONPATH=stability_aware_extension/src .venv/bin/python -m stability_aware_extension.repeatability
```

All generated run IDs and source fingerprints are recorded in their respective `run_manifest.json` files and in the master DOCX. The extension uses Python for configuration checks, rule ranking, comparisons, and report generation; PySpark is used for FP-Growth and transaction-level regional/holdout counts.

## Repository Handoff State

At handoff, the verified Git branch is `master` at HEAD `a6067e8`, tracking `origin/master`. The working tree contains uncommitted extension changes and generated SVG files. No commit or push was made during this workflow. Inspect `.gitignore` and staged candidates before any future commit; generated `results/` artifacts remain local. Raw CSV files were not copied or modified by the extension steps recorded here.

At the time this handoff was first written, the repository's setup-era status notes had not yet been reconciled. The 29 November closeout updated the root progress/configuration summaries and added later temporal validations; see `docs/FINAL_PROJECT_CLOSEOUT.md`.

## Final Status

**S32–S43:** completed to the evidence states in the crosswalk above. **S44:** handoff documentation prepared. The extension demonstrates a reproducible, descriptive stability-ranking workflow on the recorded local dataset snapshot, subject to the limitations and unrun sensitivities listed here. No claim of author-exact reproduction or general scientific superiority is made.


## Addendum — Optional Sensitivity Campaign Completed (2026-11-29)

This addendum supersedes the earlier “Limitations and Unrun Work” statements for the registered optional sensitivities only; the historical text above is retained as the status at the time it was written.

**Sensitivity status: COMPLETE / VERIFIED.** The owner executed campaign `sensitivity-campaign-v1-c68682b184b2-inputs-d83adab938-code-cf12185cb7`. The original minSupport 0.005/0.02, K=50, λ=0/1, and stronger-evidence-floor branches were reused without rerunning. Their manifests and outputs plus the main branch were revalidated. The weighted-mean selection (`weighted-selection-discovery-selection-sensitivity-weighted-mean-v1-c68682b184b2-cfg-079de35f8a-code-3309a2436d`) and locked evaluation (`evaluation-locked-holdout-evaluation-sensitivity-weighted-mean-v1-c68682b184b2-cfg-6cb71e306c-code-eae0eda74e`) both report PASS. Evaluation lock and selection-manifest SHA-256 links match.

All 8 compared branches (main plus seven registered sensitivities) have complete four-method summaries for all three holdouts. Weighted mean stability retention was Bangkok 21/25, Chonburi 15/25, and Nakhon Ratchasima 17/25 (equal-fold mean 0.7067), compared with 21/25, 15/25, and 16/25 (mean 0.6933) for the main selector. Weighted stability selected-rule overlap with main was 22/25, 21/25, and 22/25. The other three methods retained identical main selections in all folds (25/25 overlap). These are descriptive results only and do not show superiority.

Across the variants, equal-fold mean stability retention was: main 0.6933; minSupport 0.005, 0.6800; minSupport 0.02, 0.9467; K=50, 0.7800; λ=0, 0.6667; λ=1, 0.7333; stronger evidence floor, 0.8133; discovery-size-weighted mean, 0.7067. The confidence-filter/support baseline mean was 0.7733 in each K=25 branch. The apparent higher means under some settings are exploratory: the three geographic holdouts overlap in the data-generating context, main outcomes were opened before sensitivities, and no inference was run.

Final comparison bundle: `stability_aware_extension/results/sensitivity/registered-sensitivities-v1/sensitivity-campaign-v1-c68682b184b2-inputs-d83adab938-code-cf12185cb7/`. It contains five CSV tables (96 retention cells; 32 variant-method means; 9 support-threshold mining cells; 12 weighted/main overlap cells; 8-run provenance inventory), `summary.json`, `FINAL_SENSITIVITY_COMPARISON.md`, and five charts in PNG/SVG pairs. The campaign manifest indexes 17 outputs; all recorded sizes and SHA-256 hashes were verified. CSV row counts, JSON/Markdown presence, SVG XML, and PNG signatures/dimensions passed. All five charts were visually inspected.

**Remaining scientific limitations at handoff:** only three internal regional folds; no significance testing or external validation; optional selection variants are secondary/post-hoc relative to already opened main holdouts; findings inherit STEP-11 eligibility and severity/category assumptions; peak process RSS was not measured. Subsequent temporal evidence and root status reconciliation are recorded in the dated closeout addendum below.

The extension’s planned S32–S44 computational and handoff work is ready for research wrap-up, subject to the above scope limitations. Git remains uncommitted; no push was performed.

## Final project closeout addendum — 29 November 2026

The optional sensitivity campaign and temporal-validation work are now complete for their bounded documented scopes. Experiment A (2025) is verified on 5,178 eligible records. Experiment B is verified on 3,854 rows but is limited to `PARTIAL_YTD_JAN_OCT_2026`; prospective timing is not independently verified. The initial Experiment C audit had insufficient matched-window evidence; the later matched Jan–Oct run is verified on 4,282 2025 and 3,854 2026 rows, with 190 locked rules, 124 quadrant-classified rules, and 66 insufficient-evidence rules. Quadrant counts are 47 stable on both axes, 5 spatial-only stable, 36 temporal-only stable, and 36 unstable on both. Temporal totals are 83 stable, 41 unstable, and 66 insufficient. These findings are descriptive and do not support significance, causality, external generalization, or prospective-timing claims.

The root status records were reconciled and the master DOCX received an append-only closeout section after backup. Current project status and claim wording are consolidated in `docs/FINAL_PROJECT_CLOSEOUT.md`. Earlier handoff text remains as dated chronology where explicitly labeled historical.
