# BDA-STEP-12 — S26–S28 SMOTE-Tomek, Apriori, and Class Association Rules

## 1. Step and status

- **Step ID:** BDA-STEP-12
- **Master Guide steps:** S26–S28
- **Date / phase:** 17 November 2026 / original-paper independent reconstruction
- **Final status:** **VERIFIED** for the bounded input audit, per-province sampler diagnostic, full Apriori runs, CAR generation, metrics, and artifact indexing. Synthetic mining is **BLOCKED** because every resampled province fails categorical-validity checks. No author-exact reproduction is claimed.
- **Next step:** BDA-STEP-13 — pruning, threshold-grid experiments, and published-results comparison.

## 2. Objective and initial conditions

The objective was to audit the STEP-11 mining population, apply the frozen independent per-province SMOTE-Tomek diagnostic, and run Apriori/CAR only on a valid transaction population. The approved fallback was the original unresampled independent-reconstruction baseline if the complete synthetic output failed one-hot/category validity.

The source manifest ID was `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`. The verified STEP-11 artifact was `source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__paper-independent-identity-categories-v1-0dab0e14-e35791df-79e4fe83`. The fixed input populations were 23,862 selected source records and 10,656 one-hot mining-eligible source records. All raw source files were treated as immutable.

At task start, branch was `master`, HEAD was `d61fabada4ff317eb76b9ece2530fa25fbc842f5`, and the working tree already contained uncommitted STEP-10/STEP-11 work. Those changes were preserved; no commit, push, branch switch, or remote change occurred.

## 3. Inputs and protocol settings

- Input: corrected STEP-11 categorical Parquet, one-hot Parquet, vocabulary, preprocessing manifest, and the six-file raw SHA-256 manifest.
- Protocol: `paper-reconstruction-v1`, independent reconstruction only.
- Sampler: predictor-only `float64 X`, separate source-record `y`; per province; `SMOTE(sampling_strategy="auto", random_state=42, k_neighbors=5)` followed by `TomekLinks(sampling_strategy="all", n_jobs=1)`; no coercion or repair of synthetic cells.
- Apriori baseline: all original unresampled eligible source records in a province; append exactly one severity item per row; support 0.01 with inclusive exact count recheck; mlxtend 0.23.4, low-memory search, `max_len=None`.
- CAR policy: one severity item in the consequent; primary family permits other items in the consequent, sensitivity family has severity-only consequent; no severity antecedent; confidence `>= 0.4`; strict lift `> 1` reported before pruning.
- Pruning and full support/confidence grid were not run; they belong to STEP-13.
- Resource limits: one province at a time, no Spark/Python mining concurrency, start with at least 3 GiB WSL `MemAvailable`, and retain the 8 GiB laptop constraint.

## 4. Actions and commands

The following actions were executed (commands are shown in English as run):

1. Re-read required project configuration, protocol, decision/progress records, STEP-11 log, and Master Guide S26–S28; inspected current Git state.
2. Checked package compatibility, added exact pins to `requirements.lock`, and installed only binary wheels into the existing `.venv`; `pip check` reported no broken requirements.
3. Implemented the sampler diagnostic, complete Apriori support recount, CAR partitions/metric output, provincial pipeline, and synthetic fixtures.
4. Ran `PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step12-mplconfig .venv/bin/python -m pytest -q tests/test_resampling.py tests/test_apriori.py tests/test_car_rules.py tests/test_metrics.py` during development. Initial fixture failures exposed a five-row class below the configured `k_neighbors=5` minimum and a mistaken expected lift in the test. The fixtures were corrected to six rows per class and the expected lift was corrected from 5/6 to 5/3; no production-data behavior was changed to fit targets.
5. Ran `PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step12-mplconfig .venv/bin/python -m bda_arm.reproduction.pipeline --audit-only` after allowing local Spark socket access outside the sandbox.
6. Ran each separately and sequentially after the bounded pilot:
   - `PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step12-mplconfig .venv/bin/python -m bda_arm.reproduction.pipeline --province BANGKOK`
   - `PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step12-mplconfig .venv/bin/python -m bda_arm.reproduction.pipeline --province CHONBURI`
   - `PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step12-mplconfig .venv/bin/python -m bda_arm.reproduction.pipeline --province NAKHON_RATCHASIMA`
7. Rechecked the six raw SHA-256 fingerprints against `artifacts/manifests/raw_sources.json`; the source ID remained unchanged.

Spark local socket creation failed in the sandbox with `Operation not permitted`; the same approved local runs succeeded outside the sandbox. PySpark warned that PyArrow >=18 was absent and used its enabled non-Arrow fallback. No PyArrow installation was needed.

## 5. Population audit and information loss

The implementation revalidated the source manifest and every STEP-11 data/result/visualization fingerprint before reading. It recomputed the frozen eligibility expression from the categorical Parquet and confirmed exact parity with the 10,656 one-hot rows and unique `source_row_id` values.

| Exclusive eligibility partition | Source records |
|---|---:|
| Eligible | 10,656 |
| Invalid month parse (first applicable reason) | 9,357 |
| Missing vehicle category (first applicable reason) | 619 |
| Pre-2020 source year (first applicable reason) | 3,230 |
| **Selected source records** | **23,862** |

Thus 13,206 selected rows are outside the frozen mining gate. These first-applicable reasons are a mutually exclusive accounting partition, not causal attribution. Independently overlapping flags include 9,357 invalid month parses, 4,278 missing vehicle categories, 3,230 pre-2020 rows, and 3,230 missing road categories. All 3,230 pre-2020 selected rows have unclassified severity because 2019 injury subtypes are unavailable locally; no injury value was filled with zero.

| Province | FATAL | MAJOR | MINOR | Eligible rows |
|---|---:|---:|---:|---:|
| Bangkok | 102 | 104 | 4,906 | 5,112 |
| Chonburi | 143 | 122 | 2,875 | 3,140 |
| Nakhon Ratchasima | 219 | 130 | 2,055 | 2,404 |
| **Total** | **464** | **356** | **9,836** | **10,656** |

These are source-record class labels under STEP-11's independent priority rule, not the paper's affected-person counts. Among eligible rows, all 10,656 have time, road, month, and vehicle tokens. Location is absent for 616, collision for 220, cause for 143, and weather for 28; those missing factors remain all-zero factor blocks and do not produce category items. The one-hot predictor vocabulary contains 185 dimensions; with the three class indicators used for mining, the transaction matrix has 188 items. This is not the paper-reported 132 attributes.

The eligible 2023 data contain 44 repeated-ID groups and 47 excess rows across the selected provinces (Bangkok 28 groups / 30 excess rows; Chonburi 1 / 1; Nakhon Ratchasima 15 / 16). No event-ID or feature-based deduplication was performed. Original event identity and the duplicate `ACC_CODE` semantics remain unresolved.

## 6. SMOTE-Tomek results and categorical release gate

The sampler was run independently by province with severity kept out of `X`. A small structurally valid 23-row fixture verified exact parity between the explicitly staged SMOTE→Tomek sequence and configured `SMOTETomek`, including retained-index lineage. The actual local class counts were:

| Province | Original FATAL / MAJOR / MINOR | After SMOTE | After Tomek | Fractional cells after Tomek | Categorical-valid? |
|---|---|---|---|---:|---|
| Bangkok | 102 / 104 / 4,906 | 4,906 / 4,906 / 4,906 | 4,906 / 4,906 / 4,906 | 44,167 | No |
| Chonburi | 143 / 122 / 2,875 | 2,875 / 2,875 / 2,875 | 2,874 / 2,874 / 2,875 | 23,487 | No |
| Nakhon Ratchasima | 219 / 130 / 2,055 | 2,055 / 2,055 / 2,055 | 2,054 / 2,054 / 2,055 | 17,935 | No |

Each cleaned matrix also has factor-cardinality violations: Bangkok collision 146 rows, location 1,204 and weather 307; Chonburi collision 120, location 534 and weather 61; Nakhon Ratchasima collision 188, location 474 and weather 15. Factor validity requires a factor block to have either zero active values (missing factor) or exactly one. Consequently all three sampler outputs are `DIAGNOSTIC_ONLY`; no synthetic output entered Apriori or CAR. The full diagnostic matrices and retained-index lineage are preserved under ignored `data/paper_balanced/<run_id>/<province>/` artifacts. Synthetic parent indices are not exposed by the sampler and were not inferred.

The visually verified Table III targets stored in `experiments/paper_targets.yaml` are Bangkok 11,194/11,195/11,184 (total 33,573), Chonburi 6,334/6,336/6,330 (total 19,000), and Nakhon Ratchasima 4,582/4,585/4,569 (total 13,736), ordered FATAL/MAJOR/MINOR. Local event-record diagnostic counts are much lower (see preceding table); the numerical differences are recorded in `resampling_comparison.csv`, not treated as a valid like-unit target fit. Table III and local source-event populations are not certified to share a unit or historical source snapshot. No seed or filter was tuned to those values.

## 7. Apriori, CARs, metric evidence, and published comparison boundary

The invalid synthetic views were rejected. The authorized `ORIGINAL_UNRESAMPLED_INDEPENDENT_RECONSTRUCTION` baseline was mined without replacing, balancing, rounding, or filtering its source rows. Every Apriori search completed with no itemset-length cap; exact support counts were recomputed by packed-bitset joint intersections and downward closure passed.

| Province | Population | Item count | Frequent itemsets by length (1–8) | Total itemsets |
|---|---:|---:|---|---:|
| Bangkok | 5,112 | 188 | 51, 436, 1,346, 2,047, 1,734, 849, 227, 25 | 6,715 |
| Chonburi | 3,140 | 188 | 50, 439, 1,369, 2,185, 1,967, 993, 254, 24 | 7,281 |
| Nakhon Ratchasima | 2,404 | 188 | 54, 501, 1,408, 1,937, 1,527, 699, 169, 17 | 6,312 |

| Province | CAR family | Partitions enumerated | Rules at confidence >=0.4 | Also lift >1 |
|---|---|---:|---:|---:|
| Bangkok | Compound RHS | 59,386 | 21,100 | 17,543 |
| Bangkok | Severity-only RHS | 3,306 | 3,284 | 2,458 |
| Chonburi | Compound RHS | 65,623 | 20,551 | 17,142 |
| Chonburi | Severity-only RHS | 3,551 | 3,471 | 2,614 |
| Nakhon Ratchasima | Compound RHS | 49,387 | 16,118 | 13,773 |
| Nakhon Ratchasima | Severity-only RHS | 3,015 | 2,848 | 2,236 |

Published raw/pruned counts are not asserted to match these baseline counts. Rule pruning, threshold-grid experiments, and full published-rule comparison remain STEP-13. The raw-rule files record joint counts, population denominator, support, confidence, lift, canonical rule IDs, and strict lift flags. All Bangkok and Chonburi confidence-filtered rules were MINOR-consequent rules at this 0.01 support / 0.4 confidence operating point; Nakhon Ratchasima also had 11 compound-family and 7 severity-only FATAL-consequent rules. These are local output observations, not paper claims.

Metric tests use exact `Fraction` arithmetic and a five-transaction fixture: `n(A)=3`, `n(B)=2`, `n(A∩B)=1`, `N=5` yields support 1/5, confidence 1/3, and lift 5/6. A CAR fixture verifies support 2/5, confidence 2/3, lift 5/3; strict lift boundary at exactly 1 and inclusive confidence boundary at 0.4 are tested. This explicitly implements joint occurrence, while U19's printed-union notation remains a documented paper conflict, not an author-code resolution.

## 8. Resource and runtime observations

All work ran sequentially, with no concurrent Spark and mining task, no Spark cache, and `local[2]` with 1 GiB Spark driver setting for the bounded Parquet reads. Each provincial run began above the 3 GiB WSL available-memory gate. Final fingerprinted run ID: `source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__paper-reconstruction-v1-bda-step12__af4da722bc4d`. Pipeline elapsed times (after the Spark dataframe load, including sampling, mining and writing) were Bangkok 4.11055 s, Chonburi 3.95960 s, and Nakhon Ratchasima 2.56008 s. Recorded Python process high-water RSS was 287.457 MiB, 253.195 MiB, and 234.688 MiB respectively. WSL `MemAvailable` before/after each run was 3.504/2.755 GiB, 3.485/2.736 GiB, and 3.493/2.850 GiB. Final audit-only took 13.5095 s inside its measured Spark action section, Python max RSS 228.172 MiB; WSL available memory during it was 3.184 GiB before and 2.799 GiB after Spark. Java child peak RSS was not separately captured; these Python high-water figures do not represent total Spark process-tree memory.

## 9. Files created or modified

- Created `src/bda_arm/reproduction/__init__.py`, `resampling.py`, `apriori.py`, `car_rules.py`, and `pipeline.py`.
- Created `tests/test_resampling.py`, `test_apriori.py`, and `test_car_rules.py`.
- Updated `configs/paper_reproduction.yaml` and `experiments/paper_targets.yaml` with the authorized STEP-12 execution settings and visually verified Table III targets.
- Updated `requirements.lock` with exact package/transitive pins. The existing environment was not recreated.
- Created ignored versioned data diagnostics, itemsets, raw rules, run summaries/manifests, comparison CSVs, and an SVG class-balance/Table III figure under `data/paper_balanced/`, `artifacts/`, `results/`, and `visualizations/`.
- Updated `docs/TECHNOLOGY_USAGE.md` and `docs/PROGRESS.md`; created this step log. `docs/DECISION_LOG.md` was not changed because no original-author issue was resolved.
- No raw CSV, source data, canonical/STEP-11 artifact, research extension, or Git history was modified.

## 10. Provenance, validation, issues, and resolutions

The raw SHA-256 manifest was reverified; source ID remained `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`. The six verified fingerprints were:

| File | SHA-256 |
|---|---|
| `accident2019.csv` | `6c91ec98dc101ed6f9bf6899242db2d256e3a4a971d540033b14985838060988` |
| `accident2020.csv` | `b6511b50ae27eda5414267f366d39016948ea95290e5274e41823441f3546d3c` |
| `accident2021.csv` | `044f8ae0a918ec25139bef24257fe274fd17d9bfab2512c0780a7a4bbf5d50f0` |
| `accident2022.csv` | `6f7c543a302906925e32fbf6b8da5d2b1920266489ae1c978fd9887d63c4698e` |
| `accident2023.csv` | `4d6dbfa4b8e1f4dd476d81062a01c10a858b7acd174fef20cb18f29ad2fbbd55` |
| `accident2024.csv` | `2ca1e832a4fa8d29ef6adfe52623a9b447a7f0b12e61e6e7e795a1b6e4be4a10` |

Validated results include exact STEP-11 source/artifact file fingerprints; 23,862/10,656 row reconciliation; unique source-row IDs; staged/composite sampler parity on a small fixture; synthetic validity diagnostics; complete Apriori and exact support recount/downward closure; exact joint-metric and boundary fixtures; result output sizes/SHA-256 in the run manifest; and separate province runs. The focused STEP-12 plus shared metric test invocation passed **13 tests** during development. Full repository tests, final `git diff --check`, and final status are recorded in the completion response.

Issues and applied fixes:

1. Initial fixture used five minority rows, violating the frozen minimum needed by k=5; fixture changed to six, with no production parameter change.
2. CAR fixture initially expected an incorrect lift; arithmetic and expectation were corrected to 5/3.
3. Code review found province row-count aggregation used a non-tuple key; fixed before final province runs.
4. Support boundary originally used a floating epsilon; replaced by exact rational cross-multiplication for inclusive support.
5. Initial sandbox Spark execution was denied local socket access; approved local execution succeeded outside the sandbox without a networking/configuration workaround.
6. PyArrow was absent; PySpark successfully fell back to non-Arrow conversion. No extra package was added.

No original-paper uncertainty was resolved. U01 source snapshot, U03 grouping, U04 event/person severity semantics, U06 category handling, U08 132-column meaning, U09 synthetic categorical validity, U10 author sampler details, and U11–U19 mining/rule/pruning/equation issues remain at their preexisting DECISION_LOG classifications. This step confirms that the selected independent SMOTE representation is unsuitable for mining; it does not resolve how the authors handled such rows.

## 11. Artifacts and next action

The full run ID is recorded in `artifacts/manifests/paper_run_<run_id>.json`; generated outputs are indexed there with file sizes and SHA-256. Key paths:

- Input/exclusion audit: `results/paper_reproduction/<run_id>/input_audit.json`
- Province diagnostic and mining summaries: `results/paper_reproduction/<run_id>/<province>/`
- Full itemsets: `artifacts/paper/itemsets/<run_id>/<province>/`
- Raw CAR outputs: `artifacts/paper/raw_rules/<run_id>/<province>/`
- Diagnostic SMOTE matrices/lineage: `data/paper_balanced/<run_id>/<province>/`
- Published comparison and figure: `results/paper_reproduction/<run_id>/published_comparison_all_provinces.csv` and `visualizations/paper_reproduction/<run_id>/class_balance_table_iii_comparison.svg`

Proceed next only under BDA-STEP-13 authorization: implement the frozen pruning policy, run the approved support/confidence grid, and compare published counts/rules while preserving the unresolved paper/source/unit limitations. Do not interpret the current unresampled baseline as the paper's balanced experiment.
