# BDA-STEP-15 — Final Paper Reproduction Report

## 1. Step identity and status

- **Operational ID:** BDA-STEP-15
- **Date / phase:** 17 November 2026 / final original-paper independent reconstruction report
- **Status:** **VERIFIED** for report generation from existing manifests, final artifact rehashes, comparison tables, figures and documentation. **AUTHOR-EXACT REPRODUCTION REMAINS BLOCKED.**
- **Source ID:** `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`
- **Final report output version:** `c68682b184b2-7fae795de76c-2b9cf960b11b-v3`
- **No STEP-32 or extension work was started.**

## 2. Objective and initial conditions

The goal was to assemble verified BDA-STEP-01–14 findings into the final academic report and reproducibility record, recheck final run manifests and output hashes, generate nonredundant comparisons and figures, and reconcile documentation without rerunning research experiments.

Required repository instructions, progress, implementation protocol, decision log, paper analysis, technology-use table, relevant STEP-01–14 logs and final run manifests were inspected. The original paper evidence was taken from the local visually verified STEP-05 ledger; no complete PDF re-render or external download occurred in this step. At work start, branch was `master`, HEAD `d61fabada4ff317eb76b9ece2530fa25fbc842f5`, and the tree already contained uncommitted implementation/documentation files through STEP-14. Existing work was preserved.

## 3. Inputs and evidence verified

- Raw source manifest: `artifacts/manifests/raw_sources.json`; source ID matched the expected six-file identity. The existing `verify_manifest_sources` utility rehashed all six CSV files.
- STEP-11 final artifact manifest `...79e4fe83`: verified 30 recorded data/result/visualization outputs with zero missing/size/hash mismatches.
- STEP-12 final run `...af4da722bc4d`: verified 41 aggregate, provincial output and run-summary fingerprints with zero mismatches.
- STEP-13 final grid `paper-grid-af4da722bc4d-7fae795de76c`: manifest reports 240/240 complete cells; 118 aggregate/province/primary rule-and-trace file fingerprints matched.
- STEP-14 final sensitivity `balanced-sensitivity-c68682b184b2bc92-2b9cf960b11b`: manifest reports 480/480 complete cells; all 271 indexed outputs matched size and SHA-256.
- Local profile, provincial severity, eligibility, STEP-13 grid/comparison, STEP-14 class/rule/Table III/Figure 4 tables, and STEP-12 SMOTE diagnostic arrays were read from their versioned paths. No algorithm was rerun.

The source count is 149,906. The selected province count is 23,862; 20,632 selected source records were classifiable; 10,656 met the frozen mining eligibility gate. The final report records the mutually exclusive 10,656 / 9,357 / 619 / 3,230 partition and its separate overlapping quality flags.

## 4. Execution and correction history

Commands included:

```text
PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step15-mplconfig .venv/bin/python -m bda_arm.reproduction.final_report
PYTHONPATH=src .venv/bin/pytest -q
git diff --check
```

Read-only Python checks also inspected manifests, queried installed package versions, validated PNG chunk CRCs and decompressed image data using `struct`/`zlib`, and parsed SVG files with `xml.etree.ElementTree`. The `Pillow` package was not installed; its absence was handled with standard-library validation.

The first plotting run exposed a `KeyError` because the Figure 4 comparison table calls its local field `local_raw_before_lift`, not `local_raw_rules`; the generator was corrected to use the recorded schema. Matplotlib also warned that the default font lacked Thai glyphs from raw source names; the generated chart labels now use original field positions while the full Thai names remain in machine-readable tables. A subsequent audit found the initial report-generation code had not flattened STEP-13 manifest output references; the integrity check was corrected to include 10 aggregates, 12 province products and 96 primary rule/trace outputs. The v2 report directory was retained but superseded after visual review found its heatmap colorbar overlapped the Nakhon panel. The final v3 report reserves a separate colorbar axis; its rendering and manifest checks are the authoritative report outputs.

No source file, dataset, prior research artifact, dependency, Git history, branch or remote setting was modified. No report-only artifact overwrote a prior completed run.

## 5. Main results consolidated

- **Source profile:** 149,906 parsed rows versus paper-reported 129,033 (local total +20,873); exact historical source snapshot unresolved. 2019 contains 21,052 all-fields-empty rows and 19 fields; 2020–2024 have 38 fields each.
- **Provincial selection:** 23,862 local source rows versus paper-reported 24,037 persons. The unit mismatch is explicit.
- **Local independent severity:** 20,632 classifiable selected event/source rows; 3,230 selected 2019 rows remain unclassified due absent serious/minor fields; no zero imputation.
- **Representation:** 185 local predictor dimensions versus paper-reported 132; no forced feature-count match.
- **SMOTE-Tomek:** existing post-Tomek arrays contain 44,167 / 23,487 / 17,935 fractional cells in Bangkok / Chonburi / Nakhon. Categorical-invalid matrices remain diagnostic only and were not mined.
- **Recovery sensitivity:** 9,357 unambiguous M/D parse candidates; 8,928 added only to a separate branch after other frozen gates; 429 remain vehicle-gate failures.
- **Unresampled mainline default point:** 57,769 raw / 48,458 post-lift / 33,365 post-F09 rule rows across provinces.
- **Frozen ROS default point:** 18,432 / 18,432 / 9,765.
- **M/D recovery + ROS default point:** 12,487 / 12,487 / 8,084.
- **Grid completion:** STEP-13 240/240 and STEP-14 480/480. Each count is tied to a labeled population; none is an author-equivalent count.
- **Published contradictions:** Results cells total 12,531; the Conclusion's 342 variant totals 12,532; guide 12,030 remains unsupported. Bangkok MAJOR Results 341 and Conclusion 342 remain both documented.
- **Example rules:** 30 paper examples retained in the comparison table but not token-comparable without author mappings.

## 6. Documentation and generated outputs

Created:

- `docs/PAPER_REPRODUCTION_FINAL_REPORT.md`
- `docs/REPRODUCTION_FINDINGS_REGISTER.md`
- `docs/REPRODUCIBILITY_SUMMARY.md`
- This BDA-STEP-15 log
- `src/bda_arm/reproduction/final_report.py`
- `tests/test_final_report.py`

Updated:

- `docs/PROGRESS.md` with current STEP-15 status while preserving prior operational history
- `docs/TECHNOLOGY_USAGE.md` with a cumulative STEP-15 row and explicit Python/PySpark separation

Versioned CSV tables and final report manifest are in `results/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/`. They include annual profile, source missingness, eligibility accounting, local class counts, Table I person comparison, Table III ROS comparison, Table IV/Figure 4 comparisons, published rule targets/examples, ROS rule counts and all baseline threshold cells. The manifest fingerprints 33 report products.

Nine figures were produced in both SVG and PNG under `visualizations/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/`: annual source records, missingness, mining population, local class labels, SMOTE categorical validity, ROS input class populations, branch rule counts, baseline grid heatmap and Figure 4 numeric comparison. Captions accompany each. All nine SVGs parsed; all nine PNGs passed signature, CRC and compressed-data validation.

## 7. Tests, environment, and resource notes

- Full suite: **81 passed**, 14 Matplotlib/PyParsing deprecation warnings; the final validation run took 2.92 s (earlier post-test runs took 3.18 and 4.14 s).
- Final output integrity: STEP-11 30/30, STEP-12 41/41, STEP-13 118/118, STEP-14 271/271; no size/hash mismatches.
- Final grids: STEP-13 240/240 and STEP-14 480/480, zero incomplete cells.
- `git diff --check`: PASS at final validation.
- Installed versions rechecked: Python 3.12.3, Java 17.0.21.0.3, PySpark 4.3.0, Py4J 0.10.9.9, NumPy 2.2.6, pandas 2.2.3, scikit-learn 1.6.1, imbalanced-learn 0.14.0, mlxtend 0.23.4 and Matplotlib 3.10.1. No packages were installed.
- STEP-15 did not start Spark, preprocessing or mining. Its peak memory/runtime were not instrumented. Prior measured STEP-13/14 runtimes and RSS are recorded in `REPRODUCIBILITY_SUMMARY.md`.

## 8. Remaining limitations and final classification

All U01–U19 remain author-evidence issues; independent reconstruction decisions and validation are not author-method resolutions. Source snapshot, grouping maps, unit of analysis, complete 132-dimensional vocabulary, missing/other handling, author sampler settings, CAR consequent policy, Table IV units, pruning semantics and equation (1) interpretation remain unresolved. The paper's sample rules cannot be matched without a source-token crosswalk.

- **COMPLETED IMPLEMENTATION:** authorized source profiling through baseline and sensitivity mining/reporting modules.
- **VERIFIED INDEPENDENT RECONSTRUCTION:** source-preserving datasets, recorded populations, completed grids, ROS validity and checked artifact lineage.
- **NOT REPRODUCED:** author-exact targets and methods where evidence is absent or contradictory.
- **BLOCKED AUTHOR-EXACT:** full paper-equivalent dataset, schema, sampling and rule results.
- **NOT STARTED:** Master Guide S32 and the Spark stability-aware extension.

## 9. Final state and handoff

STEP-15 is complete for its reporting scope. Raw CSV fingerprints are unchanged. No commit or push was made. The next phase must be separately authorized and should first state whether it seeks new author evidence or a distinctly labeled extension. This completion does not automatically authorize S32 or the Spark extension.
