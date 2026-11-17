# BDA-STEP-11 — S17–S25 Original-Paper Preprocessing

**Date:** 17 November 2026  
**Project phase:** Original-paper reproduction, independent reconstruction implementation  
**Status:** **VERIFIED for bounded implementation and structural validation; PAPER_METHOD_EQUIVALENCE_BLOCKED.** No SMOTE-Tomek, Apriori, CAR, pruning, or extension experiment was run.

## 1. Objective

Implement and execute the Master Guide S17–S25 preprocessing sequence on the final BDA-STEP-10 canonical Parquet artifact. Preserve all raw source records, record assumptions as independent engineering choices, compare local provincial evidence with published Table I without forcing a match, and generate validated categorical and transaction representations for later gated work.

## 2. Initial conditions and evidence boundaries

- Repository: `/home/humaira/projects/bda_stability_aware_arm`, existing Ubuntu WSL2 project; branch `master`. At task start, the working tree already contained the uncommitted BDA-STEP-10 files and documentation changes; these were preserved. No commit, push, or branch/remote mutation occurred.
- Input source ID: `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`.
- Input canonical artifact: `data/canonical/source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__trams-canonical-preserve-v1-0dab0e1479f9-53fdad77/`.
- Input canonical count: 149,906 source records. BDA-STEP-10 records 21,052 fully empty 2019 rows retained and 2023 `ACC_CODE` repeats: 1,641 groups / 1,702 excess rows, each repeated group containing distinct raw rows.
- The mapping config is marked `independent_reconstruction`. S17–S25 implementation is not evidence that the local source snapshot or the author coding is identical to the paper.
- Primary paper comparison: *Association Rule Mining of Road Traffic Accidents in Thailand*, p. 3 Table I (province severity distributions) and p. 3 Table II (selected attributes and time categories). Master Guide S17–S25 provided sequencing and validation requirements. Spark is an implementation technology here, not an attribution to the original authors.
- WSL available memory before the final run: 3.657 GiB; host `/` free disk was previously observed near 949 GiB. The Spark process used `local[2]`, driver memory setting `2g`, four shuffle partitions, no cache. Final run elapsed 201.564 seconds, Python max RSS 228.17 MiB, Spark Java RSS at end 2,635.7 MiB, and WSL available memory after Spark 1.092 GiB. This is a material memory reduction; avoid running concurrent Spark work.

## 3. Files created or modified

Created:

- `configs/category_mappings.yaml` — exact province labels, evidence-supported direct maps, temporal bin boundaries, identity-token fallback, and strict independent severity/missingness policy.
- `configs/paper_reproduction.yaml` — versioned independent run configuration; SMOTE-Tomek, Apriori, CAR and subsequent experiments remain `NOT_RUN`/gated.
- `experiments/paper_targets.yaml` — verified Table I target values and comparison semantics.
- `src/bda_arm/shared/preprocessing.py` — strict pure parsing/classification helpers, Spark provincial/categorical processing, transaction eligibility, item/one-hot creation, checks, summaries, manifests and static SVG writers.
- `src/bda_arm/shared/transactions.py` — item-array / one-hot contract validation.
- `src/bda_arm/shared/metrics.py` — exact rational support/confidence/lift utilities and rule-side validation. Unit fixtures only; no rule mining.
- `tests/test_preprocessing.py`, `tests/test_transactions.py`, `tests/test_metrics.py` — focused synthetic unit tests.
- `docs/TECHNOLOGY_USAGE.md` — cumulative evidence-qualified technology table for BDA-STEP-01–11.
- This implementation log.

Updated:

- `docs/DATA_DICTIONARY.md` — independent mappings, coverage, transaction views, provenance and limitations.
- `docs/PROGRESS.md` — S17–S25 status and next implementation boundary.
- `docs/DECISION_LOG.md` — evidence record and links to U03/U04/U06/U08/U09; STEP-06 issue states are unchanged.

Generated ignored/versioned outputs are under `data/provincial/`, `data/categorical/`, `data/transactions/`, `results/paper_preprocessing/`, `visualizations/paper_preprocessing/`, and `artifacts/manifests/`. Final manifest:

`artifacts/manifests/paper_input_source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__paper-independent-identity-categories-v1-0dab0e14-e35791df-79e4fe83.json`

Final output artifact ID:

`source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__paper-independent-identity-categories-v1-0dab0e14-e35791df-79e4fe83`

## 4. Implementation and execution

The first sandboxed Spark startup failed because local network-interface socket creation was denied. An approved execution rerun started PySpark successfully. The first full pipeline attempt then exposed a duplicate `raw_month` output-column selection in the categorical Parquet projection. The select list was corrected to emit each raw factor column once; the next run completed. Review also found that the first summary represented `23,862 source records - 24,037 paper individuals` as an arithmetic difference. That comparison is scientifically invalid because the units differ. The report was changed to encode `NOT_COMPARABLE_DIFFERENT_UNITS`, and a third, corrected run was generated with a distinct code fingerprint. No prior generated version was overwritten or deleted.

Commands executed from the repository root (the PySpark command required permission to create local Spark sockets):

```text
PYTHONPATH=src .venv/bin/python -m bda_arm.shared.preprocessing
PYTHONPATH=src .venv/bin/python -m bda_arm.shared.preprocessing
PYTHONPATH=src .venv/bin/python -m bda_arm.shared.preprocessing
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests
PYTHONPATH=src .venv/bin/python -m py_compile src/bda_arm/shared/preprocessing.py src/bda_arm/shared/transactions.py src/bda_arm/shared/metrics.py
PYTHONPATH=src .venv/bin/python -c 'from bda_arm.shared.artifacts import load_manifest, verify_manifest_sources; m=load_manifest("artifacts/manifests/raw_sources.json"); verify_manifest_sources(m); print(m["source_id"], len(m["sources"]))'
git diff --check
git status --short --branch
```

PySpark logged that PyArrow/Pandas were absent and therefore used its non-Arrow UDF fallback. This did not require installing packages. The run used Python UDFs and local Spark; it did not use Pandas, run a distributed cluster, or cache the complete dataset.

## 5. Province selection and published Table I

Selection uses only the exact three source labels in the mapping config; it performs no fuzzy normalization or alias expansion.

| Source filename year | Bangkok | Chonburi | Nakhon Ratchasima | Selected records |
|---:|---:|---:|---:|---:|
| 2019 | 1,422 | 930 | 878 | 3,230 |
| 2020 | 1,689 | 1,102 | 797 | 3,588 |
| 2021 | 1,199 | 961 | 825 | 2,985 |
| 2022 | 1,723 | 1,124 | 828 | 3,675 |
| 2023 | 2,668 | 1,304 | 1,087 | 5,059 |
| 2024 | 2,917 | 1,387 | 1,021 | 5,325 |
| **Total** | **11,618** | **6,808** | **5,436** | **23,862** |

Accounting invariant: 149,906 canonical source records = 23,862 selected exact-label province records + 126,044 records outside those labels or with missing province. These counts are source records, not individuals. The original paper's Table I reports 24,037 individuals affected: Bangkok 11,670; Chonburi 6,902; Nakhon Ratchasima 5,465. These totals cannot be directly compared by subtracting local record counts from people counts. Published Table I severity values are FATAL/MAJOR/MINOR: Bangkok 208/255/11,207; Chonburi 292/266/6,344; Nakhon Ratchasima 549/312/4,604. The paper's severity dimension counts people, whereas this independent implementation labels source records.

The generated `table_i_person_count_comparison.csv` separately aggregates available local casualty-count fields and documents coverage. Local fatality people sums are Bangkok 238, Chonburi 338, and Nakhon Ratchasima 659 (2019–2024 source coverage). Local serious/minor sums are respectively 270/5,336; 403/2,214; and 478/3,558, from 2020–2024 only because those two fields are absent in 2019. Therefore those Table I components and local totals are partial and cannot certify reproduction. The differing record/person units, incomplete 2019 subtypes, and unknown historical snapshot are all retained; no count is forced to a target.

For the independently assigned **source-record** severity labels (not Table I people), classifiable record counts are: Bangkok FATAL/MAJOR/MINOR 190/216/9,790; Chonburi 254/233/5,391; Nakhon Ratchasima 441/260/3,857. These sum to the 20,632 classifiable records. The remaining 3,230 selected records are 2019 records (Bangkok 1,422, Chonburi 930, Nakhon Ratchasima 878) with incomplete/absent severity dimensions. These row labels use the independent priority policy and are not directly comparable to the paper's person counts.

## 6. Empty 2019 rows and repeated event IDs

- **2019 all-empty rows:** All 21,052 rows are still present in the original CSV and the canonical S16 Parquet. They have no exact province value and so naturally fall outside the exact-label provincial subset. The implementation did not delete or content-filter them from the source/canonical layer. The complete record accounting and all-province label report retain this distinction.
- **2023 full-year ID repeats:** The prior S16 audit found 1,641 `ACC_CODE` repeated groups and 1,702 excess rows among 23,841 source rows; each repeated group contains distinct raw row content. This ambiguity remains unresolved and no deduplication was performed.
- **2023 selected-province ID repeats:** 294 repeated-ID groups and 318 excess rows were observed in the three selected provinces. These are a subset of the full-year figures and likewise remain separate records.
- `source_row_id` remains a provenance row key and is not presented as an accident event ID.

## 7. Mappings, severity, missingness, and transaction views

The config defines eight predictors: time, road, month, vehicle, location, collision, cause, and weather. Time uses the frozen Table II minute bins through strict supported clock/Excel fraction handling. Month is derived from strictly supported occurrence-date encodings. Road values use only exact source-supported labels. Weather receives four literal direct mappings; unsupported composite values remain exact identity tokens. Vehicle, cause, location, and collision values use deterministic exact-value hash tokens where author group mappings are missing. Original raw values remain included in the categorical records and category profile.

No 2019 mapping is invented for road agency or the first-vehicle field `รถคันที่ 1`; later `รถคันที่1` is not equated based on spacing alone. Location/collision mappings do not claim the paper's 63-to-25 or 92-to-30 recodings. Multi-cause/list expansion is not performed. U03 remains BLOCKED_PENDING_EVIDENCE; U01, U04, U06, U08 and U09 retain their previous states and limitations.

Severity parser requires three complete nonnegative integer strings and applies the independent priority: FATAL if fatalities ≥1; otherwise MAJOR if serious injuries ≥1; otherwise MINOR. It does not fill missing values with zero. Mixed outcome dimensions are separately flagged and casualty counts are retained. Of 23,862 selected source records, 20,632 received an independent record-level label; 3,230 selected 2019 rows remain unclassified because injury subtype fields are absent.

| Factor | Missing/unavailable selected records | With category |
|---|---:|---:|
| Time | 0 | 23,862 |
| Road | 3,230 | 20,632 |
| Month | 9,357 | 14,505 |
| Vehicle | 4,278 | 19,584 |
| Location | 1,382 | 22,480 |
| Collision | 469 | 23,393 |
| Cause | 1,214 | 22,648 |
| Weather | 64 | 23,798 |

The generated transaction gate requires year ≥2020, a complete severity label, valid-or-missing temporal parses, and nonmissing road and vehicle categories. It yielded 10,656 records. The report does not yet attribute the entire eligibility attrition to individual conjuncts; the gate remains an explicitly independent choice. Item-array and one-hot views each contain 10,656 rows with identical `source_row_id` populations. The item view has unique sorted category tokens and one severity token. One-hot has binary 0/1 values; each present factor activates one token, missing factors activate none; severity is outside X and in `y`.

The vocabulary has 185 predictor category dimensions. The paper reports 132 encoded attributes, but the local snapshot, missing values, mappings and detailed author category membership do not establish equivalence. No columns were merged, removed, or re-tuned to force 132.

## 8. Output artifacts and figures

- Provincial Parquet: `data/provincial/<final-artifact-id>/records/`
- Categorical Parquet: `data/categorical/<final-artifact-id>/records/`
- Transaction arrays and one-hot Parquet: `data/transactions/<final-artifact-id>/items/` and `onehot/`
- Review tables and summary: `results/paper_preprocessing/<final-artifact-id>/`
- Figures: `visualizations/paper_preprocessing/<final-artifact-id>/province_source_records.svg` and `classifiable_event_severity_counts.svg`
- Combined manifest: `artifacts/manifests/paper_input_<final-artifact-id>.json`

The manifest includes source and S16 artifact identity, source/config/code fingerprints, row counts, output paths, per-file SHA-256/size entries, validation state, limitations, and resource data in the summary. The first successful generated report (suffix `2e3ca7fa`) is retained, not overwritten; because it included an invalid record-minus-person subtraction, it is superseded. The corrected final report (suffix `79e4fe83`) marks the comparison `NOT_COMPARABLE_DIFFERENT_UNITS` and must be used for downstream review.

## 9. Validation performed

- All six source fingerprints were rechecked using `load_manifest` and `verify_manifest_sources`; source ID remained `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`.
- Canonical input count 149,906; selected 23,862; unselected/missing-province 126,044; all six per-year and per-province counts recorded.
- Categorical output retains selected source rows, including unclassified 2019 cases; no record deduplication.
- Item and one-hot outputs each have 10,656 rows, unique source-row IDs, identical populations, exact 0/1 cells, one category per present factor, and reconstruction parity.
- Input hashes were reverified after processing; no raw input was written.
- Full repository unit tests: **45 passed** (`unittest discover -s tests`). Focused new preprocessing/transaction/metrics tests also passed during development; no experiment code was invoked.
- Python byte-compilation passed for preprocessing, transaction, and metric modules.
- `git diff --check` passed after validation; final status recorded in completion response.
- No packages were installed. The run logged PyArrow/Pandas absent and fell back to non-Arrow Spark UDF execution.

## 10. Issues, resolutions, and remaining blockers

1. Spark local socket creation was denied in the initial sandboxed attempt. Approved local Spark execution then succeeded; no configuration or package workaround was introduced.
2. The initial successful pipeline attempt failed on a duplicate `raw_month` selection. The categorical projection was corrected to emit each raw factor field exactly once and rerun.
3. An output summary initially represented unlike units as a direct arithmetic difference. The field was replaced by an explicit non-comparable status and all outputs regenerated under a distinct code/config fingerprint. The earlier version is preserved and labeled superseded in documentation.
4. Spark is resource hungry relative to the WSL memory available; final job used roughly 2.6 GiB Java RSS and reduced available memory to 1.092 GiB. Do not run concurrent heavy workloads.
5. PyArrow/Pandas are not installed; native non-Arrow Spark UDF path worked. No dependency addition is necessary for this ticket.

Unresolved: U01 paper snapshot equivalence; U03 author grouping maps; U04 person/event severity semantics; U06 author NULL/other rules; U08 132-column interpretation; U09 valid synthetic categorical representation; repeated 2023 identifiers; 2019 injury subtypes and road/vehicle availability; independent transaction gate attrition decomposition; all SMOTE-Tomek/Apriori/CAR/pruning author behavior. Exact reproduction is not claimed.

## 11. Next step

The requested next module is **SMOTE-Tomek + Apriori + association-rule generation**. Existing protocol gates must be applied before execution: category-valid synthetic data and the U03/U09 restrictions must not be bypassed or described as author-faithful. Begin no resampling/mining during this ticket; any diagnostic or independent branch requires its specific approved execution scope.
