# Final Paper Reproduction Report

**Snapshot scope:** This Paper 1 report records evidence available through BDA-STEP-15 (17 November 2026). The separate Spark extension and temporal-validation work were completed later and are summarized in [the final project closeout](FINAL_PROJECT_CLOSEOUT.md); this report's Paper 1 findings and claim boundaries remain unchanged.

## Abstract

This report consolidates the verified implementation and experimental evidence available through BDA-STEP-14 for an independent reconstruction of *Association Rule Mining of Road Traffic Accidents in Thailand* (Kuptabut and Songleknok, 2025). The six locally supplied annual TRAMS files contain 149,906 parsed records, whereas the paper reports a historical national source population of 129,033. The locally verified pipeline preserves raw provenance, constructs an explicitly independent event-record representation, completes an unresampled Apriori/CAR baseline and two RandomOverSampler (ROS) sensitivities, and records where the paper's SMOTE-Tomek output is invalid for categorical transaction mining. The mining grids completed 240/240 unresampled cells and 480/480 ROS sensitivity cells. These are completed independent reconstructions; author-exact reproduction remains blocked by source-snapshot, mapping, unit, resampling, rule-semantics and target inconsistencies.

## 1. Introduction and scope

The study examines association rules for road-accident severity in Bangkok, Chonburi and Nakhon Ratchasima. This project attempted a traceable reconstruction from six local TRAMS annual CSVs (2019–2024), maintaining a separate future Spark extension. Apache Spark was used as a local implementation technology for ingestion and preprocessing; it is not attributed to the original authors.

The current report uses verified manifests and generated artifacts from the final STEP-11, STEP-12, STEP-13 and STEP-14 runs. It does not rerun preprocessing or mining. The original paper's nine-page source and visual evidence ledger from BDA-STEP-05 are the publication target source. Exact equations, unlabeled chart bars and unresolved author mappings remain qualified as described below.

## 2. Original-paper methodology and evidence boundary

The paper reports 129,033 national records and 37 source attributes. It says that 28 attributes were excluded and ten retained, but Table II lists eight predictors plus severity (nine entries), and another passage refers to eight accident-related attributes. The paper describes per-province preprocessing, one-hot encoding with 132 binary attributes, SMOTE-Tomek, Apriori, class association rules, support/confidence/lift filtering and redundancy pruning.

The paper's Table II specifies eight predictor factors: time, road, month, vehicle, location, accident characteristics, cause and weather. It reports time bins T1–T8, road codes HIG/RUR/EXP, months M1–M12 and example category codes. It reports location grouping from 63 to 25 values and accident-characteristic grouping from 92 to 30, but the complete membership maps are unavailable. Severity is described as fatal when at least one death is reported, major for serious injury, and minor for minor/no injury; the unit and mixed-outcome priority are not fully specified.

Equation (1)'s rendered record-set numerator uses a union, while the surrounding text and standard itemset support imply joint occurrence. The local implementation uses joint-count support as an explicitly independent interpretation. Confidence and lift use that same joint count. This choice is mathematically coherent for the mined CARs but does not resolve the paper's literal printed equation (U19).

## 3. Local data and reconstructed pipeline

### 3.1 Source inventory and profile

The source manifest ID is `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`. All six source SHA-256 values were rechecked against the manifest during report generation. The files strictly decoded as UTF-8 with BOM, had comma delimiters and no malformed-width rows. Their logical record counts were:

| Year | Rows | Columns | SHA-256 prefix |
|---:|---:|---:|---|
| 2019 | 40,246 | 19 | `6c91ec98dc10` |
| 2020 | 21,239 | 38 | `b6511b50ae27` |
| 2021 | 20,062 | 38 | `044f8ae0a918` |
| 2022 | 20,566 | 38 | `6f7c543a3029` |
| 2023 | 23,841 | 38 | `4d6dbfa4b8e1` |
| 2024 | 23,952 | 38 | `2ca1e832a4fa` |
| **Total** | **149,906** | — | — |

The total is 20,873 greater than the paper's 129,033 reported national records. This difference is not corrected by row deletion; it may reflect snapshot, population or scope differences that remain unresolved. The 2019 file contains 21,052 all-fields-empty rows, retained in source and canonical data. The 2019 schema differs materially from later years. Event IDs repeat in 2023, but duplicate-ID records were retained because event identity could not be resolved by ID alone.

### 3.2 Canonical and paper-specific preprocessing

Canonical ingestion retained all 149,906 source records, preserved source fields as text and attached provenance. The paper-specific independent preprocessing selected 23,862 rows with exact target-province names: Bangkok 11,618, Chonburi 6,808 and Nakhon Ratchasima 5,436. These are local source records, not the paper's 24,037 affected persons.

Independent event-record severity classification labeled 20,632 selected records. The remaining 3,230 selected 2019 records lack serious/minor injury fields and were not assigned zero counts. Of all selected records, 10,656 met the frozen mining eligibility gate. The mutually exclusive accounting is 10,656 eligible, 9,357 invalid-month parse, 619 missing vehicle category and 3,230 pre-2020 source year. Other field-quality flags overlap and are not additive. The final independent representation uses 185 predictor dimensions, not the paper's reported 132; no columns were added or merged to force the target.

The Step-14 parser audit found that all 9,357 frozen invalid-month rows are valid M/D/YYYY values whose D/M/YYYY interpretation is impossible. A separately labeled recovery branch adds 8,928 records that pass all other unchanged gates; 429 still fail the vehicle gate. The baseline date policy was not changed, and ambiguous slash dates were not reinterpreted.

### 3.3 Imbalance handling and transaction validity

The Step-12 SMOTE-Tomek diagnostic arrays contained fractional values in one-hot predictors. Post-Tomek matrices contained 44,167, 23,487 and 17,935 fractional feature cells for Bangkok, Chonburi and Nakhon Ratchasima, respectively. Multiple factor blocks also had invalid multi-active categories. These matrices were not rounded, repaired or mined.

Step-14 therefore ran two categorical-valid ROS sensitivities using full source-row duplication, `sampling_strategy="auto"`, `random_state=42`: the frozen 10,656-row eligibility population and the separate 8,928-row month-recovery addition. Each province was balanced independently. All six matrices passed binary, factor-cardinality, label and source-lineage checks, and repeated seed-42 sampling was deterministic. ROS is not the authors' SMOTE-Tomek procedure and is reported only as an independent sensitivity.

### 3.4 Apriori, CARs, metrics and pruning

The valid unresampled branch used Python/mlxtend Apriori at minimum support 0.01, full itemset length (`max_len=None`), low-memory mode and exact support recounts. It produced 6,715, 7,281 and 6,312 frequent itemsets for Bangkok, Chonburi and Nakhon Ratchasima. CAR analyses used both compound-RHS and severity-only-RHS policy variants; neither consequent interpretation is claimed to recover the authors' exact rule generator.

The unresampled baseline's threshold/pruning grid completed 240/240 cells. The two ROS populations completed 480/480 cells. The mainline uses inclusive support/confidence boundaries, strict lift greater than one and the independent deterministic F09 policy. F09 compares rules with identical antecedents; a strict consequent superset dominates only when confidence and lift are no lower. It records one trace row per candidate. Pruning and threshold settings are fully versioned and hashed in the run manifests.

## 4. Experimental environment and reproducibility identity

Execution used the existing Ubuntu WSL2 project and `.venv`; no dependency was installed during STEP-15. Verified versions at reporting time: Python 3.12.3, Java 17.0.21.0.3, PySpark 4.3.0, Py4J 0.10.9.9, NumPy 2.2.6, pandas 2.2.3, scikit-learn 1.6.1, imbalanced-learn 0.14.0, mlxtend 0.23.4 and Matplotlib 3.10.1. PySpark served ingestion/preprocessing and bounded Parquet selection/audit; Python performed all Apriori, CAR, pruning, grid analysis and final plots. The Spark stability-aware FP-Growth extension has not started.

The principal run IDs are source ID `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`; STEP-11 artifact `source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__paper-independent-identity-categories-v1-0dab0e14-e35791df-79e4fe83`; STEP-12 run `source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__paper-reconstruction-v1-bda-step12__af4da722bc4d`; STEP-13 run `paper-grid-af4da722bc4d-7fae795de76c`; STEP-14 run `balanced-sensitivity-c68682b184b2bc92-2b9cf960b11b`.

## 5. Results

### 5.1 Provincial class populations

The 10,656 eligible unresampled local source-record labels were: Bangkok 102 fatal / 104 major / 4,906 minor; Chonburi 143 / 122 / 2,875; and Nakhon Ratchasima 219 / 130 / 2,055. These are event/source-record classes under an independent severity rule, not the paper's affected-person counts. Table I reports 24,037 persons across the three provinces (Bangkok 11,670; Chonburi 6,902; Nakhon Ratchasima 5,465). Its severity cells are preserved in the generated comparison table with unit labels; no direct equality test is asserted.

### 5.2 Balanced populations and Table III

For the frozen ROS population, each province was expanded to its majority class count: Bangkok 4,906 per class (14,718 total), Chonburi 2,875 per class (8,625 total) and Nakhon Ratchasima 2,055 per class (6,165 total). In the month-recovery ROS branch, the corresponding per-class counts were 8,777, 5,367 and 3,854 (26,331, 16,101 and 11,562 totals). The paper's Table III reports respectively 11,194/11,195/11,184; 6,334/6,336/6,330; and 4,582/4,585/4,569 for fatal/major/minor. Local ROS counts and paper numbers differ in source snapshot, event/person semantics and sampling method. This is a numeric comparison only.

### 5.3 Rule counts and threshold grid

At support 0.01 and confidence 0.4, unresampled baseline rule totals across provinces were 57,769 raw, 48,458 after strict lift filtering and 33,365 after F09 pruning. Frozen ROS totals were 18,432 / 18,432 / 9,765. Month-recovery ROS totals were 12,487 / 12,487 / 8,084. All are population-specific rule rows; they are not interchangeable author counts.

The paper's nine Results-section pruned cells sum to 12,531. Using its Conclusion's Bangkok major value 342 rather than 341 yields 12,532. The guide's aggregate 12,030 is unsupported by the visually verified paper and does not equal the guide's listed cell sum. All alternatives remain visible. At the default unresampled threshold, no Bangkok/Chonburi fatal or major rules were retained; Nakhon had nine fatal and 9,545 minor rules after F09. Chonburi fatal local counts were zero throughout the Step-13 grid, whereas the paper's Figure 4 visibly labels 16 points from 460 down to 3. The paper's counting unit and local token mapping are unresolved; the plot compares numbers only.

Tables V–VII contain 30 recorded published example rules in the comparison ledger. They remain `NOT_COMPARABLE_NO_AUTHOR_TOKEN_CROSSWALK`; local examples are not presented as matches. The full threshold grids, raw/pruned class-level counts, Table IV candidate comparisons and Figure 4 point comparisons are provided as machine-readable CSV files under the versioned results folder.

### 5.4 Figures and original figures

Nine final figures are generated in both SVG and PNG: annual source records; source-field missingness; frozen mining-population accounting; local provincial source-record severity; SMOTE categorical validity failures; ROS input class populations; default-point rule-count branch comparison; unresampled threshold-grid heatmaps; and paper Figure 4 versus local Chonburi-fatal candidates. Each has a caption file. The generated figures do not attempt to recover exact unlabeled values from the paper's Figures 2 and 3.

Original Figure 1 is a workflow schematic and is discussed as the paper's architecture; local technologies are distinguished. Figure 2 shows province severity distributions but no exact bar labels, so only qualitative visual observations are available. Figure 3 likewise has no exact count labels and one vehicle tick remains uncertain. Figure 4's 16 visible numeric point labels were captured and compared as described above. Tables I–VII are accounted for in the comparison data and narrative; Tables V–VII remain token-incomparable.

## 6. Positive and negative findings

**Positive findings:** all six current source files match their SHA-256 manifest; all 149,906 rows are retained through canonical ingestion; no malformed-width CSV rows were reported; source and generated provenance are traceable; local preprocessing has explicit exclusive row accounting; the unresampled and ROS grids are complete; all ROS outputs pass categorical transaction checks; and output hashes in the final STEP-11–14 manifests were checked by the final report builder.

**Negative findings:** the local source total differs from the paper's reported national total; the 2019 schema is materially different and 21,052 source rows are empty; 3,230 selected 2019 records cannot receive the independent three-class severity label without absent fields; the local feature vocabulary has 185 dimensions rather than 132; the author SMOTE-Tomek diagnostic is categorically invalid; and rule populations/counts differ substantially from published targets.

**Unresolved:** author dataset snapshot, exact feature selection, location/collision maps, missing/other rules, event/person unit, source ID meaning, SMOTE parameters and categorical treatment, Apriori configuration, CAR consequent policy, threshold boundaries, pruning comparator, Table IV counting unit, U17/U18 result contradictions and equation (1) remain open (U01–U19). Full issue-by-issue lineage is in `REPRODUCTION_FINDINGS_REGISTER.md` and the append-only `DECISION_LOG.md`.

## 7. Interpretation and limitations

The implementation is complete for the authorized independent pipeline and its diagnostics. It is not an exact reproduction. Differences may arise from source snapshot, population, person-versus-event unit, schema, category maps, eligibility exclusions, severity policy, sampling, rule interpretation, and the paper's unresolved numerical/methodological inconsistencies. The current evidence cannot isolate a single cause or establish which local pipeline variant best matches the authors.

No value was tuned to force the published counts. ROS provides a valid duplicate-row sensitivity but cannot stand in for author SMOTE-Tomek. The 9,357 month records support a controlled parser sensitivity, not a baseline correction. Table II's 132-column target and category aggregation are not reverse-engineered by padding or arbitrary grouping. Published examples cannot be matched without an author token crosswalk.

## 8. Conclusion and status classification

- **COMPLETED IMPLEMENTATION:** source manifests, profiling, source-preserving canonical ingestion, independent preprocessing, categorical validity diagnostics, Apriori/CAR, F09 pruning, baseline threshold grid, ROS and date-recovery sensitivities, comparison artifacts and this report.
- **VERIFIED INDEPENDENT RECONSTRUCTION:** 149,906-row current-source profile; 23,862 exact-province records; 10,656 frozen eligible records; 20,632 classifiable selected records; complete 240/480-cell grids; validated ROS matrices; outputs indexed to recorded runs.
- **NOT REPRODUCED:** author-exact 129,033 historical source population, 24,037 person population, 132-feature representation, author category groupings, author SMOTE-Tomek balanced data, published Table IV/VII count semantics, full rule examples and exact published rule totals.
- **BLOCKED AUTHOR-EXACT STAGES:** source equivalence, category/vocabulary equivalence, author sampler equivalence, complete severity/unit equivalence, rule-policy equivalence and uncontested target certification. Master Guide S32 and the Spark extension are not started.

The next research phase requires a separate decision about unresolved author evidence or a clearly named extension objective. STEP-15 does not claim readiness to begin S32 or the Spark extension automatically.

## Data and figure locations

- Tables: `results/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/`
- Figures: `visualizations/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/`
- Artifact verification summary: `final_report_manifest.json` in the results folder.
- Primary source: Kuptabut, N. and Songleknok, S. (2025), *Association Rule Mining of Road Traffic Accidents in Thailand*, Engineering, Technology & Applied Science Research 15(6), 28613–28621. DOI: [10.48084/etasr.12933](https://doi.org/10.48084/etasr.12933).
