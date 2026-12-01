# BDA-EXT-TEMP-STEP-04 — Spatial × Temporal Stability Handoff

**Historical preparation status (superseded): CODE READY / AWAITING USER EXECUTION.** The initial Experiment C run and later matched-window validation have since been owner-executed; see the closeout addendum and `docs/FINAL_PROJECT_CLOSEOUT.md`.

## Closeout status — initial and matched classifications (29 November 2026)

The initial unmatched-window Experiment C run verified its 190-rule joins and spatial classifications, but correctly assigned `NOT_ASSIGNED_MATCHED_WINDOW_UNAVAILABLE` and marked all 190 rules as having insufficient temporal evidence. The subsequent matched Jan–Oct 2025/2026 run is the temporal classification used in closeout. Its manifest and all indexed output size/hash records passed. It classified 124 rules and retained 66 as `INSUFFICIENT_EVIDENCE`: 47 regionally stable + temporally stable; 5 regionally stable + temporally unstable; 36 regionally unstable + temporally stable; and 36 unstable on both axes. Temporal totals were 83 stable, 41 unstable, and 66 insufficient. This is descriptive evidence, not a significance test.

## Experiment B verification record

Owner execution reported `STATUS=PASS` for run `temporal-2026-v1-42cdd12055c5-cfg-f2072e01b0-code-0a26112d02`. Independent verification checked the run manifest and every one of its ten listed files against byte size and SHA-256. All three PNG files have valid signatures and dimensions; all CSVs parse with the expected record counts. The 190 rule-metric rows were independently recomputed from integer contingency counts, and the 21 method rows, 27 severity rows, and 525 comparison rows were present and consistent. The frozen selection run and selection-lock hash match the 2025 run. B is marked **VERIFIED for the pinned 2026 YTD validation scope**, with prospective timing explicitly unverified.

- Source: 18,448 records, 10,098,288 bytes, SHA-256 `42cdd12055c5a1f26b965ec5dda3bf0d43684ecd1a21c3e976836d9a1a89d232`.
- Eligible event records: 3,854 — Bangkok 1,915; Chonburi 1,078; Nakhon Ratchasima 861. Excluded rows: 14,594, including 14,279 outside the three regions and 315 missing required vehicle values.
- Event-level severity: Bangkok FATAL 42 / MAJOR 41 / MINOR 1,832; Chonburi 45 / 30 / 1,003; Nakhon Ratchasima 64 / 47 / 750.
- Occurrence coverage: `PARTIAL_YTD_JAN_OCT_2026`, 2026-01-01 to 2026-10-31. Acquisition and source cutoff remain UNKNOWN. `ACC_CODE` is absent, so event overlap is NOT TESTABLE.
- Output manifest SHA-256: `46fdd445988e20262f1966bbcacfe647c5831d5315f631aa239960021e1d0db7`.
- Frozen selection lock SHA-256: `f6462714537cd05fa8a50c2aa3d199a052fb5ce85901fceb9dac7dbb99734abb`.

Four-method retained rules, each with denominator 25, were: Bangkok confidence-filter/support 22, pooled confidence 3, pooled lift 12, stability 3; Chonburi 20, 5, 7, 6; Nakhon Ratchasima 17, 10, 10, 13. These are descriptive results. They are not significance claims. The saved cross-temporal table explicitly marks 2025 full-year versus 2026 January–October as `NOT_COMPARABLE_2025_FULL_YEAR_VS_2026_JAN_OCT`; all between-year deltas are unavailable.

## Experiment C protocol

The primary candidate universe is the union of the four primary method lists (`four_method_selected_rule_ids`) under each frozen fold, keyed by `fold_id × rule_id`. It excludes the secondary three-ranker group and sensitivity selectors. Current lock files yield 190 unique fold-rule records: 76 for `holdout_bangkok`, 60 for `holdout_chonburi`, and 54 for `holdout_nakhon_ratchasima`.

For each fold-rule, the spatial axis joins the two discovery-region rows from `regional_metrics.csv` with the separate held-out-region row from `holdout_rule_metrics.csv`; discovery metrics are not used for the held-out province. The three regions are Bangkok, Chonburi, and Nakhon Ratchasima. Each region must meet the frozen evidence floor (antecedent count ≥20, joint count ≥5, support ≥0.002). With adequate evidence, spatial status is STABLE when the max-minus-min regional confidence is ≤0.10 (inclusive) and lift is >1 in all three regions; otherwise it is UNSTABLE. Insufficient, undefined, missing, or invalid evidence is not converted into instability.

The temporal axis requires a common calendar window across the historical holdout, 2025, and 2026. The existing 2025 rule metrics cover full-year 2025; Experiment B covers only January–October 2026, and the owner prohibited rerunning A/B. Consequently C must mark temporal evidence INSUFFICIENT for every rule and leave all four spatial × temporal quadrants unassigned. This is an evidence limitation, not a finding that the rules are temporally unstable. The code will still report spatial classifications and a full period-evidence ledger.

## Files created

- `configs/spatial_temporal_v1.json` — pins the primary method group, fold/region mapping, all five input run/manifest identities, spatial threshold/evidence floor, temporal comparison gate, and resource limits.
- `src/stability_aware_extension/spatial_temporal.py` — verifies all upstream manifests and indexed outputs, validates selected-rule membership and exact metric arithmetic, classifies spatial stability, marks mismatched temporal evidence insufficient, and writes versioned tables/figures and a SHA-256 run manifest.
- `tests/test_spatial_temporal.py` — synthetic tests for the inclusive 0.10 boundary, unstable cases, evidence-floor handling, and temporal-window insufficiency.
- `docs/SPATIAL_TEMPORAL_IMPLEMENTATION_HANDOFF.md` — this execution contract.

## Expected owner execution

From the repository root, run once:

```bash
PYTHONPATH=stability_aware_extension/src:src .venv/bin/python -m stability_aware_extension.spatial_temporal
```

Expected success prints `STATUS=PASS`, `LOCKED_PRIMARY_RULES=190`, `INSUFFICIENT_TEMPORAL_EVIDENCE=190`, `FIGURES=2`, and `TEMPORAL_QUADRANTS=NOT_ASSIGNED_MATCHED_WINDOW_UNAVAILABLE`. Output is written to a new immutable directory under `stability_aware_extension/results/temporal/spatial_temporal/`.

Expected files: `run_manifest.json`, `rule_classifications.csv`, `spatial_region_evidence.csv`, `temporal_period_evidence.csv`, `insufficient_evidence.csv`, `quadrant_counts_by_fold_severity.csv`, `quadrant_membership_counts_by_fold_method_severity.csv`, `spatial_confidence_range_vs_min_lift.png`, and `spatial_temporal_quadrants.png`.

The command uses Python and small existing CSV/JSON artifacts only. It does not start Spark, access raw CSVs, change A/B artifacts, or install packages. A PASS means inputs and classification bookkeeping validated; it does not mean any temporal quadrant was scientifically established. The owner should share terminal output, the run manifest, rule classifications, spatial/temporal evidence tables, insufficient-evidence table, and figure files.
