# BDA-STEP-14 — Balanced Mining Sensitivity and SMOTE Validity Audit

## 1. Step identity and status

- **Operational ID:** BDA-STEP-14
- **Master Guide coverage:** S26–S31 applied to separately labeled balancing sensitivities; S32 is **NOT COMPLETED**.
- **Date / phase:** 17 November 2026 / original-paper independent reconstruction.
- **Status:** **VERIFIED** for the SMOTE categorical-validity audit, bounded RandomOverSampler sensitivities, 480/480 threshold cells, comparison outputs, and indexed artifact fingerprints. **AUTHOR-EXACT SMOTE-TOMEK REPRODUCTION REMAINS BLOCKED.**
- **Final run ID:** `balanced-sensitivity-c68682b184b2bc92-2b9cf960b11b`.
- **Run manifest:** `artifacts/manifests/balanced_sensitivity_balanced-sensitivity-c68682b184b2bc92-2b9cf960b11b.json` (ignored local artifact).
- **Next:** BDA-STEP-15 final reproduction report, subject to the project owner's authorization.

## 2. Initial conditions and scope

The required repository context, implementation protocol, decision log, progress record, STEP-11–13 records, `configs/environment.yaml`, source manifest, STEP-11–13 artifacts, Master Guide S26–S32 sections, and the existing visually verified paper targets were inspected. The local paper PDF was not re-rendered; the STEP-05 visual-verification evidence remains the source for Tables III–VII and Figure 4 values. No scientific extension or Spark FP-Growth experiment was started.

At start the branch was `master`, HEAD was `d61fabada4ff317eb76b9ece2530fa25fbc842f5`, and the repository already had uncommitted STEP-10–13 changes. Those changes were preserved. The raw source ID was `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`; the STEP-11 artifact suffix was `79e4fe83`; the STEP-12 run suffix was `af4da722bc4d`; STEP-13 run was `paper-grid-af4da722bc4d-7fae795de76c`.

Execution remained in Ubuntu WSL2. Python 3.12.3, Java 17, and PySpark 4.3.0 were reused. Existing NumPy, pandas, imbalanced-learn, scikit-learn, mlxtend, and Matplotlib packages were used; nothing was installed or upgraded. PySpark warned that PyArrow >=18 was unavailable and transparently used its configured non-Arrow `toPandas` fallback. PySpark was used only to select/read versioned Parquet input and audit recovery candidates; sampling, mining, rules, metrics, pruning, and figures ran in Python.

Commands used for the final run and validation:

```text
PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step14-mplconfig .venv/bin/python -m bda_arm.reproduction.balanced_sensitivity --province NAKHON_RATCHASIMA
PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step14-mplconfig .venv/bin/python -m bda_arm.reproduction.balanced_sensitivity --province BANGKOK
PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step14-mplconfig .venv/bin/python -m bda_arm.reproduction.balanced_sensitivity --province CHONBURI
PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step14-mplconfig .venv/bin/python -m bda_arm.reproduction.balanced_sensitivity --audit-recovery
PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step14-mplconfig .venv/bin/python -m bda_arm.reproduction.balanced_sensitivity --finalize-existing-run balanced-sensitivity-c68682b184b2bc92-2b9cf960b11b
PYTHONPATH=src .venv/bin/pytest -q
git diff --check
```

Additional focused regression runs targeted `tests/test_balanced_sensitivity.py`, `tests/test_pruning.py`, and `tests/test_grid.py`; `compileall` checked the new module.

## 3. Operational / Master Guide crosswalk

The operational and Master Guide identifiers are separate namespaces. The currently authorized ticket uses **BDA-STEP-14** for this additional balanced sensitivity after BDA-STEP-13. It reuses the relevant algorithmic coverage in **S26–S31**: Step-12 diagnostics and mining, followed by Step-13 pruning/grid policies, applied to new explicitly labeled populations. The final Master Guide item **S32 — Validate research gap and extension requirements — remains NOT COMPLETED** and was not performed.

The older implementation-protocol backlog and the later operational ticket sequence do not map one-to-one (the older backlog associates BDA-STEP-14 with S20/S21 and BDA-STEP-20 with S30/S31, while the executed sequence associates BDA-STEP-13 with S29–S31). This record does not renumber or modify Master Guide S01–S44, claim S32 completion, or silently overwrite the frozen historical backlog. The current authorization crosswalk is: **BDA-STEP-14 (operational) → this balanced-sensitivity module using S26–S31 methods; S32 → not completed.**

## 4. SMOTE-Tomek validity findings

Existing STEP-12 diagnostic NPZ files were inspected without changing them. The synthetic matrices contain nonbinary fractional interpolation values in one-hot categorical inputs. Severity remained a separate `y` vector and was not part of predictor X; the issue is categorical predictors, not severity leakage.

| Province | Post-Tomek matrix | Fractional cells | Rows with fractions | Invalid collision blocks | Invalid location blocks | Invalid weather blocks |
|---|---:|---:|---:|---:|---:|---:|
| Bangkok | 14,718 × 185 | 44,167 | 9,573 | 146 | 1,204 | 307 |
| Chonburi | 8,623 × 185 | 23,487 | 5,425 | 120 | 534 | 61 |
| Nakhon Ratchasima | 6,163 × 185 | 17,935 | 3,741 | 188 | 474 | 15 |

Other factors did not show multi-active category blocks in the prior diagnostic, but the fractional cells alone violate the binary transaction contract. The invalid arrays were neither rounded, repaired, nor mined. The failure follows from applying continuous neighbor interpolation to one-hot data; a categorical-valid author SMOTE-Tomek policy, author parameters, and categorical post-cleanup behavior remain unavailable. SMOTENC was not run: the approved input is already one-hot, no evidenced native-category reconstruction or author mapping exists, and no SMOTENC output policy was approved. The alternative below is not attributed to the authors.

## 5. Invalid-month and other eligibility-loss audit

STEP-12 had reported 23,862 selected provincial records and 10,656 mining-eligible records. Its exclusive first-applicable exclusion partition is 9,357 invalid month parses, 619 missing vehicle categories, and 3,230 pre-2020 records. Overlapping quality flags include 4,278 missing vehicle, 3,230 missing road, and 3,230 unclassified severity; these flags are not additive. No injury values were imputed and the frozen eligibility baseline was not altered.

A read-only audit of the versioned STEP-11 categorical Parquet found that every one of the 9,357 `invalid_date` rows is a valid, year-consistent M/D/YYYY value for which D/M/YYYY is impossible (day >12). This is evidence of a recoverable parser-format discrepancy, not evidence that the original authors used M/D/YYYY. The parser policy in the frozen baseline remains unchanged. The 7,258 slash dates valid under the existing parser but ambiguous between M/D and D/M were not reinterpreted.

| Province | Unambiguous M/D candidates | Added after all unchanged eligibility gates | Still fail at least one other frozen gate |
|---|---:|---:|---:|
| Bangkok | 4,475 | 4,065 | 410 |
| Chonburi | 2,729 | 2,713 | 16 |
| Nakhon Ratchasima | 2,153 | 2,150 | 3 |
| **Total** | **9,357** | **8,928** | **429** |

The 429 were not added; the read-only gate breakdown shows that all 429 lack the required vehicle category (Bangkok 410, Chonburi 16, Nakhon Ratchasima 3). This is a remaining mapping/eligibility failure, not a date parse failure. No invalid time, missing road, or unclassified-severity failures occurred among these uniquely parseable candidates. The overlapping gate counts are retained in `recovery_population_audit.json` and are not summed as exclusive reasons. Baseline source selection, class definition, factor missingness, and all non-month gates were held fixed. The recovery population is a separate parser-sensitivity branch, with only source rows that pass those same remaining gates added. Category identity tokens observed only in recovered rows are represented by a recovery-branch-only extension of the deterministic token vocabulary; the baseline's 185 features and transactions are unchanged. The extra tokens remain exact local identities, not paper groupings.

## 6. Independent categorical balancing and validation

`configs/balanced_sensitivity.yaml` freezes two populations: (1) the unchanged STEP-11 eligible baseline, and (2) that baseline plus the 8,928 uniquely recoverable M/D rows. Each province/population was balanced independently with imbalanced-learn `RandomOverSampler(sampling_strategy="auto", random_state=42)`. It duplicates complete source rows and creates no synthetic feature values. Severity remains separate from X and appears exactly once as a transaction class item. Duplicates retain `source_row_id` lineage and have unique `balanced_row_id` copy numbers.

Before and after balancing, checks required exact finite 0/1 X, valid FATAL/MAJOR/MINOR y values, exactly aligned row IDs, valid factor groups with at most one active category (zero only for a missing source factor), no predictor severity token, and exact equality between sampled X/y and the `sample_indices_` source rows. RandomOverSampler was executed twice in memory with the same seed and outputs/sample indices matched exactly. No missing factor was imputed. Factor-specific zero-active blocks are recorded in each `province_summary.json`.

| Province | Population | Before FATAL / MAJOR / MINOR | After each class | Rows after ROS | Raw / lift>1 / F09 rules at support .01, confidence .4 |
|---|---|---|---:|---:|---:|
| Bangkok | Frozen baseline | 102 / 104 / 4,906 | 4,906 | 14,718 | 8,076 / 8,076 / 4,306 |
| Bangkok | M/D recovery | 184 / 216 / 8,777 | 8,777 | 26,331 | 5,206 / 5,206 / 3,453 |
| Chonburi | Frozen baseline | 143 / 122 / 2,875 | 2,875 | 8,625 | 5,782 / 5,782 / 2,754 |
| Chonburi | M/D recovery | 254 / 232 / 5,367 | 5,367 | 16,101 | 4,302 / 4,302 / 2,608 |
| Nakhon Ratchasima | Frozen baseline | 219 / 130 / 2,055 | 2,055 | 6,165 | 4,574 / 4,574 / 2,705 |
| Nakhon Ratchasima | M/D recovery | 440 / 260 / 3,854 | 3,854 | 11,562 | 2,979 / 2,979 / 2,023 |

All local rules in these mainline rows passed strict lift >1. Per-class raw / post-lift / post-F09 counts are in `rule_count_comparison.csv` and summarized below; the lift count equals the raw count in every row.

| Population | Province | Class | Raw | After lift >1 | After F09 |
|---|---|---|---:|---:|---:|
| Frozen | Bangkok | FATAL | 1,820 | 1,820 | 764 |
| Frozen | Bangkok | MAJOR | 3,069 | 3,069 | 1,148 |
| Frozen | Bangkok | MINOR | 3,187 | 3,187 | 2,394 |
| Frozen | Chonburi | FATAL | 1,617 | 1,617 | 680 |
| Frozen | Chonburi | MAJOR | 2,284 | 2,284 | 769 |
| Frozen | Chonburi | MINOR | 1,881 | 1,881 | 1,305 |
| Frozen | Nakhon Ratchasima | FATAL | 1,332 | 1,332 | 846 |
| Frozen | Nakhon Ratchasima | MAJOR | 1,335 | 1,335 | 538 |
| Frozen | Nakhon Ratchasima | MINOR | 1,907 | 1,907 | 1,321 |
| M/D recovery | Bangkok | FATAL | 1,121 | 1,121 | 596 |
| M/D recovery | Bangkok | MAJOR | 1,171 | 1,171 | 627 |
| M/D recovery | Bangkok | MINOR | 2,914 | 2,914 | 2,230 |
| M/D recovery | Chonburi | FATAL | 1,047 | 1,047 | 625 |
| M/D recovery | Chonburi | MAJOR | 1,407 | 1,407 | 690 |
| M/D recovery | Chonburi | MINOR | 1,848 | 1,848 | 1,293 |
| M/D recovery | Nakhon Ratchasima | FATAL | 994 | 994 | 674 |
| M/D recovery | Nakhon Ratchasima | MAJOR | 466 | 466 | 303 |
| M/D recovery | Nakhon Ratchasima | MINOR | 1,519 | 1,519 | 1,046 |

The exact provincial/class results and all five variants × 16 thresholds are preserved in the machine-readable outputs.

## 7. Apriori, CAR, pruning, grid, and published comparison

Each of the six balanced matrices underwent a complete mlxtend Apriori search with inclusive minimum support 0.01, `max_len=None`, and low-memory mode; itemsets were recounted with exact packed-bitset intersections and downward-closure validation. Both frozen CAR families ran: compound RHS (mainline) and severity-only RHS (sensitivity). The 48-cell-per-branch/province grid consists of five predeclared variants (primary F09, strict thresholds V6, severity-only RHS V7, no lift V8, strict-lift pruning V9) evaluated at four support × four confidence settings. Each province was processed sequentially. No itemset or rule search was truncated.

Published Table III numbers are carried as numeric references only: Bangkok 11,194 / 11,195 / 11,184; Chonburi 6,334 / 6,336 / 6,330; Nakhon Ratchasima 4,582 / 4,585 / 4,569 (FATAL / MAJOR / MINOR). The local values above count resampled source-record labels in the independent eligible population; the paper's snapshot, class unit, sampling target, and event/person semantics are unresolved. Neither branch matches those three-number groups; no count was forced.

The ROS branches differ from the STEP-13 unresampled baseline, but remain incomparable to author results. At the primary default point, STEP-13 had 57,769 raw / 48,458 post-lift / 33,365 post-F09 rule rows overall. The frozen-gate ROS branch has 18,432 raw / 18,432 post-lift / 9,765 post-F09 rows; M/D recovery has 12,487 / 12,487 / 8,084. The ROS branches and class-level results are in `rule_count_comparison.csv`. Table IV and Figure 4 comparisons are in `table_iv_comparison.csv` and `figure4_comparison.csv`; Chonburi-FATAL local raw candidates range from 1,617 at support .01/confidence .4 in frozen baseline to 1,047 in recovery, compared numerically to Table IV's 18 and Figure 4's 460. These candidate counts do not establish like-for-like rule units or author replication. Table V–VII examples remain token-incomparable without the author category crosswalk. U17's 12,030/12,531/12,532 and U18's 341/342 contradictions are preserved; this step does not select a canonical target.

## 8. Resource observations and issues

Runs were sequential and resource-gated. Available WSL memory before final province jobs was about 3.5 GiB. After the Nakhon run it briefly measured 2.85 GiB, so the next province did not start until a later check measured 3.8 GiB available. After Bangkok it briefly measured 2.78 GiB; Chonburi likewise waited for the next check above the 3 GiB start gate. Province-level Python peak RSS was approximately 265 MiB Nakhon, 335 MiB Bangkok, and 294 MiB Chonburi. Each balancing/mining/grid branch took roughly 8–13 seconds after Parquet input load; provincial wall times were approximately 41, 39, and 50 seconds including Spark selection and two branch computations. The final Spark recovery audit and plotting were run separately; no concurrent Spark/mining process ran.

Errors and fixes:

1. First recovery pilot encountered identity category tokens absent from the baseline vocabulary. The recovery rows were preserved as a distinct population with a branch-local deterministic token extension; frozen baseline tokens and outputs were untouched.
2. A subsequent pilot exposed a vocabulary-record/map shape mix-up. It was corrected to build the recovery map from the recorded feature entries; the failed attempt remains in ignored versioned outputs/manifest and is not used for findings.
3. Final comparison aggregation initially expected the wrong severity-grid filename, and the representative-rule figure expected the wrong output-tree nesting. Both paths were corrected. Completed branch summaries were revalidated (80 cells each) before a finalizer regenerated aggregate CSVs/figures and indexed outputs; no mining was rerun during this fix.
4. A subsequent audit validation initially rejected valid numeric month tokens 1–12 during recovery-vocabulary factor checks. The validator now explicitly accepts only the verified month-token range while retaining factor-prefix checks for other tokens. Focused tests passed. Recovery source rows remained validated against factors and labels.

Superseded/incomplete ignored results are preserved: `...-dd76a5fc37a0` is an incomplete failed pilot (invalid vocabulary record shape); `...-c158f784a7bd` is a prior failed pre-finalization output directory; the final successful run is `...-2b9cf960b11b`. An early failure before run-manifest creation is not represented by a persistent manifest. None of these artifacts was deleted or substituted for the final run.

## 9. Files and artifacts

Created:

- `configs/balanced_sensitivity.yaml`
- `src/bda_arm/reproduction/balanced_sensitivity.py`
- `tests/test_balanced_sensitivity.py`
- This implementation log.

Updated:

- `docs/PROGRESS.md`
- `docs/DECISION_LOG.md` (append-only step evidence and ID crosswalk)
- `docs/TECHNOLOGY_USAGE.md`

Versioned, git-ignored outputs:

- `data/paper_balanced/<run_id>/<branch>/<province>/random_oversampled_transactions.npz`, source-copy lineage, and recovered-date lineage.
- `artifacts/paper/balanced_sensitivity/<run_id>/<branch>/<province>/` itemsets, CAR candidates, and summaries.
- `results/paper_reproduction/balanced_sensitivity/<run_id>/` province summaries, threshold grids, primary rule outputs, class-balance/rule-count/Table-IV/Figure-4/example comparisons, and `recovery_population_audit.json`.
- `artifacts/manifests/balanced_sensitivity_<run_id>.json`, including input/output fingerprints, source identity, all grid statuses, and recovery audit.
- `visualizations/paper_reproduction/balanced_sensitivity/<run_id>/class_balance_ros.svg`, `rule_count_comparison.svg`, `confidence_lift_ros_sensitivity.svg`, and `figure4_ros_numeric_comparison.svg`.

The final manifest indexes 271 files. The six source-file SHA-256 values are unchanged and independently verified:

| File | SHA-256 |
|---|---|
| `accident2019.csv` | `6c91ec98dc101ed6f9bf6899242db2d256e3a4a971d540033b14985838060988` |
| `accident2020.csv` | `b6511b50ae27eda5414267f366d39016948ea95290e5274e41823441f3546d3c` |
| `accident2021.csv` | `044f8ae0a918ec25139bef24257fe274fd17d9bfab2512c0780a7a4bbf5d50f0` |
| `accident2022.csv` | `6f7c543a302906925e32fbf6b8da5d2b1920266489ae1c978fd9887d63c4698e` |
| `accident2023.csv` | `4d6dbfa4b8e1f4dd476d81062a01c10a858b7acd174fef20cb18f29ad2fbbd55` |
| `accident2024.csv` | `2ca1e832a4fa8d29ef6adfe52623a9b447a7f0b12e61e6e7e795a1b6e4be4a10` |

## 10. Validation and remaining scientific blockers

- Complete repository suite after the implementation and new regression tests: **77 passed**, 14 Matplotlib/PyParsing deprecation warnings. The focused balanced-sensitivity file had **12 passed**; module compilation passed.
- Six raw-file hashes matched the original source manifest. All 271 output size/SHA-256 entries matched the final run manifest after finalization.
- Six balanced transaction NPZs independently checked: exact binary values, eight nonempty factor vocabularies, at most one active category per factor (zero permitted for source-missing factors), valid severity vocabulary, correct balanced class counts, and recorded source row ID/sample-index lineage. Run-time checks independently verify exact sampled X/y equality and repeat-seed equality.
- All three provinces × two populations × 80 cells completed: **480/480**; zero incomplete final-grid cells.
- No SMOTE fractional arrays were mined. No raw CSV, upstream STEP-11/12/13 inputs, original paper, or Master Guide was modified. No package was installed, no branch/remote/Git history changed, and no commit/push occurred.
- `git diff --check` and actual final Git status are recorded in the completion response.

Open limitations remain: U01 historical snapshot; U03 author category grouping; U04 event/person label semantics; U06 missing/other policy; U08 132-feature mapping; U09 author SMOTE-Tomek synthetic categorical behavior; U10 original sampler settings; U11 author Apriori details; U12 threshold boundaries; U13 consequent policy; U14 lift filtering; U15 author pruning; U16 Table IV counting unit; U17 rule totals; U18 example metrics; U19 equation (1) support wording. RandomOverSampler is only an independent duplicate-row sensitivity and is not a substitute claim for SMOTE-Tomek. The M/D parser branch is a controlled sensitivity, not a baseline correction or recovered author rule. S32, final synthesis, and the Spark extension remain incomplete.

## 11. Recommended next step

Prepare **BDA-STEP-15 — final reproduction report** from the verified STEP-11–14 evidence, preserving the separate baseline, categorical RandomOverSampler sensitivity, parser-recovery sensitivity, diagnostic-only invalid SMOTE branch, and unresolved author-equivalence blockers. Do not claim exact reproduction or start the extension from this result.
