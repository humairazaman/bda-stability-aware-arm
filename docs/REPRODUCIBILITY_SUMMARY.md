# Reproducibility Summary

## Reproduction identity

| Layer | Identifier / frozen version | Evidence |
|---|---|---|
| Raw sources | `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45` | `artifacts/manifests/raw_sources.json`; six source SHA-256 values were rechecked by STEP-15. |
| Canonical schema | `trams-canonical-preserve-v1` | STEP-10 artifact manifest and `configs/data_schema.yaml`. |
| Paper mapping | `paper-independent-identity-categories-v1` | STEP-11 manifest; schema config SHA-256 `0dab0e1479f9d4d5c60d4b25990dd1167a78e8104b0673b4877534eeaec99b96`; category mapping config SHA-256 `e35791dfb74e8cc66453f898f0cf1e04b0ed316658c046c6ea5533bef45d7956`. |
| STEP-11 implementation | Artifact suffix `79e4fe83` | Implementation SHA-256 `79e4fe833e4e2fd11387d7640c657314b343a8aa10b8d0adca3b85466968324f`. |
| Mining config | `paper-reconstruction-v1-bda-step12` | Used by STEP-12/13 and the unresampled branch; full source/config/code references are in each run manifest. |
| STEP-13 grid | `paper-grid-af4da722bc4d-7fae795de76c` | Config SHA-256 `ddce08450834acae1f6cc4eba066e3fee35c89a0162bfbce7233f917fc9ca542`; target SHA-256 `cb966abb89a2acf31486c7c6d623474f757281a5f2990a1331e5e7b04ff3604d`; 240/240 cells. |
| STEP-14 sensitivities | `balanced-sensitivity-c68682b184b2bc92-2b9cf960b11b` | Config SHA-256 `75e1015036d4f7bce40789e4474106194d44a24daf035533c41281d71e90ed38`; implementation SHA-256 `2b9cf960b11b4a0dc81febd31c2940c1ad9f3a77d1bef941a91864b60ecd89a7`; 480/480 cells. |
| STEP-15 report build | `c68682b184b2-7fae795de76c-2b9cf960b11b-v3` | Run ID is embedded in the final report manifest and table/figure directories. V2 is retained but superseded after visual review found a colorbar overlap in its heatmap. |

The complete six-file source hashes and byte sizes remain in `artifacts/manifests/raw_sources.json`. Source URL and acquisition date are `UNKNOWN`. Earlier failed and superseded manifests and output directories are retained, but only the final IDs above support the final claims.

## Environment verified at the STEP-15 snapshot

| Component | Version |
|---|---:|
| Python | 3.12.3 |
| Java | 17.0.21.0.3 |
| PySpark | 4.3.0 |
| Py4J | 0.10.9.9 |
| NumPy | 2.2.6 |
| pandas | 2.2.3 |
| scikit-learn | 1.6.1 |
| imbalanced-learn | 0.14.0 |
| mlxtend | 0.23.4 |
| Matplotlib | 3.10.1 |

No dependency was installed during STEP-15. At that report snapshot, PySpark was used for bounded source ingestion/preprocessing and recovery-population Parquet audit/selection, while Python performed Apriori, CAR generation, metric calculations, pruning, threshold grids and final report figures. Subsequent extension work is summarized in the closeout addendum below: PySpark FP-Growth and held-out regional/temporal scoring were executed in the separate extension branch.

## Verified populations and experimental states

- Six annual files: 149,906 parsed source records; no malformed-width records. All raw SHA-256 hashes match the source manifest.
- Canonical source records: 149,906; selected target-province records: 23,862; classifiable selected records: 20,632; transaction-eligible baseline: 10,656.
- Exclusive eligibility partition: 10,656 eligible, 9,357 invalid-month parse, 619 missing vehicle, 3,230 pre-2020 source year.
- Parser recovery: 8,928 records pass unchanged remaining gates; 429 still fail vehicle availability. This is a separate sensitivity population.
- Unresampled independent baseline: full-length Apriori/CAR and STEP-13 grid, 240/240 cells complete.
- STEP-12 author-style SMOTE-Tomek diagnostic: invalid fractional/factor category representation; not mined.
- Frozen-gate ROS and M/D-recovery ROS: valid duplicate-row sensitivity branches; 480/480 grid cells complete. These are not attributed to the authors.
- Author-exact reproduction: blocked by U01–U19 evidence gaps and contradictions; see `REPRODUCTION_FINDINGS_REGISTER.md`.
- At the STEP-15 snapshot, Master Guide S32 and the stability-aware Spark extension had not started. Their later completion status is recorded in the closeout addendum below.

## Artifact fingerprints rechecked in STEP-15

| Artifact layer | Indexed files | Mismatches |
|---|---:|---:|
| STEP-11 final preprocessing outputs | 30 | 0 |
| STEP-12 final aggregate/province outputs | 41 | 0 |
| STEP-13 final grid, aggregates and primary rule/trace outputs | 118 | 0 |
| STEP-14 final balanced sensitivity outputs | 271 | 0 |
| STEP-15 versioned comparison tables and figures | 33 indexed products in v3 | 0 at generation; report manifest records per-file size and SHA-256 |

The final STEP-15 figure directory contains nine SVGs and nine PNGs. All PNG chunk CRCs and compressed image data were validated using the Python standard library; all SVGs parsed as XML. The report manifest records fingerprints for generated CSVs/JSON and visual SVG/PNG files. Caption text files are ancillary descriptions and are not counted in the 33-product fingerprint list.

## Tests and validation

- Full repository test suite after STEP-15 code/tests: **81 passed**, 14 Matplotlib/PyParsing deprecation warnings. Earlier runs took 3.18 and 4.14 seconds; final validation took 2.92 seconds.
- Source manifest: strict schema and all six raw source hashes reverified.
- Artifact manifests: STEP-11 30/30, STEP-12 41/41, STEP-13 118/118 and STEP-14 271/271 outputs match recorded size and SHA-256.
- Grid completeness: STEP-13 240/240 and STEP-14 480/480; zero incomplete cells in both final manifests.
- `git diff --check`: recorded in the STEP-15 log.
- Original CSVs were not rewritten. No expensive mining, sampling, preprocessing, Spark session or package installation was run for STEP-15.

## Resource and runtime observations

Final report generation rehashed existing artifacts and source files and rendered figures. It did not run a mining experiment. STEP-15 peak memory and wall-time were not instrumented; no new resource benchmark is claimed.

Previous verified work recorded sequential per-province execution. STEP-13 Python peak RSS was approximately 94.60–117.95 MiB with 35.52–70.34 s per province. STEP-14 peak RSS was approximately 265–335 MiB with 39–50 s per province; WSL available memory was checked between jobs and runs waited for the recorded >3 GiB start gate. STEP-11 Spark processing used `local[2]`, 2 GiB driver memory, four shuffle partitions and no cache; observed Java RSS reached about 2.64 GiB and available memory fell to about 1.09 GiB after that earlier preprocessing run. These are historical run observations, not STEP-15 resource measurements.

## Warnings and known evidence gaps at STEP-15 snapshot

- Report plotting emitted one Matplotlib warning that a colorbar axes was not fully compatible with `tight_layout`; the PNG/SVG outputs passed structural/readability validation. No Thai-glyph warning remained after figure labels used source-field positions rather than unsupported Thai font glyphs.
- The local STEP-15 report generator is `src/bda_arm/reproduction/final_report.py`; generation command and any corrected draft attempt are recorded in `BDA-STEP-15_FINAL_REPRODUCTION.md`.
- Paper Table I/III units may differ from local event/source-record populations. Table IV's counting unit is unresolved. Tables V–VII cannot be token-matched without the author's category crosswalk. Figures 2/3 have no exact bar-value labels.
- Reported 12,030, 12,531 and 12,532 totals remain separate. Bangkok MAJOR 341 and 342 remain separate. No target was selected by tuning local outputs.

## Closeout addendum — 29 November 2026

This later addendum does not rewrite the Paper 1 reproduction snapshot above. The original-paper branch remains a verified independent reconstruction, not an author-exact reproduction; U01–U19 and the paper's published numerical contradictions remain unresolved where identified in the final closeout.

The separate Spark extension completed regional FP-Growth, stability-aware selection, locked held-out regional evaluation, registered descriptive sensitivities, and temporal validation. The 2025 and 2026 temporal files have separate provenance manifests from the six-file Paper 1 source set. Experiment A was verified on 5,178 eligible 2025 records. Experiment B was verified on 3,854 records and remains labeled `PARTIAL_YTD_JAN_OCT_2026`; prospective timing is not independently verified. The matched Jan–Oct comparison verified 4,282 2025 and 3,854 2026 records across 190 frozen rules.

Matched spatial × temporal classification: 47 rules were stable on both axes; 5 regionally stable but temporally unstable; 36 regionally unstable but temporally stable; 36 unstable on both; and 66 had insufficient temporal evidence. Temporal totals were 83 stable, 41 unstable, and 66 insufficient. These are descriptive classifications, not significance tests. The regional design contains three held-out province folds and does not establish external generalization.

Current closeout integrity check: 156 tests passed (14 Matplotlib/PyParsing deprecation warnings); compileall and JSON parsing passed; the Paper 1 v3 report manifest indexed 33 products with matching recorded sizes/hashes; 33 extension run manifests indexed 391 output files with matching sizes/hashes; and all eight raw CSVs matched the two applicable source manifests. Runtime check on 29 November 2026 reported Python 3.12.3, OpenJDK 17.0.21.1, PySpark 4.3.0 and the dependency versions listed in `docs/FINAL_PROJECT_CLOSEOUT.md`. The closeout audit and paths are in `docs/FINAL_PROJECT_CLOSEOUT.md` and `docs/implementation_logs/BDA-FINAL-CLOSEOUT.md`.
