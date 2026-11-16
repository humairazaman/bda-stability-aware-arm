# Original-Paper Implementation and Reproducibility Protocol

Protocol ID: `paper-reconstruction-v1`. Date: 16 November 2026.
Operational freeze: BDA-STEP-07. Scientific context: S01/S02; prospective S14–S31 execution contract.
Status: FROZEN FOR IMPLEMENTATION HANDOVER; no implementation, installation or experiment authorized by this document alone.

## 1. Authority, scope and claim boundaries

Scientific authority: Kuptabut and Songleknok (2025), *Association Rule Mining of Road Traffic Accidents in Thailand*, DOI10.48084/etasr.12933. Local source: `/mnt/c/Users/PMLS/Desktop/MS/3rd-Semester/big data/Project/project-guide/1.Association Rule Mining of Road Traffic Accidents in Thailand.pdf`. Source SHA-256 and visually verified Tables I–VII/Figures1–4 are recorded in [PAPER_ANALYSIS.md](PAPER_ANALYSIS.md). The existing local visual audit was not repeated. Relevant II.A–D/III.A and pruning descriptions were re-read through publisher text; equation symbols remain governed by the STEP-05 local visual observation, not damaged text extraction.

Implementation authority: external `MASTER_IMPLEMENTATION_GUIDE.md`, Version1.0, 11 November 2026, Parts1–11, especially Parts4–7 and S14–S31. Earlier Markdown/DOCX equivalence is retained as historical evidence. Historical guide instructions to initialize Git, acquire absent files or install the environment do not override completed work. The guide's retained aggregate12030 is contradicted by its own cells and must not be adopted.

[P] means author-reported, [D-F] means a frozen independent engineering/reconstruction decision, and [U] means unknown author behavior. Existing [P]/[D]/[U] evidence remains in the scientific register; freezing a decision does not convert it into [P]. The operational protocol and later machine configuration must identify `claim_level=independent_reconstruction`. Optional unresampled outputs additionally identify `population_kind=original_unresampled`; they are not balanced-paper reproduction results.

An author-exact claim remains blocked by U01/U03/U08/U09 and other missing settings. U16–U18 constrain selected comparisons without blocking source auditing. All U01–U19 identifiers and S02 resolution states remain intact. S02 states describe historical knowledge; this freeze governs selected independent behavior. No output may be called exact reproduction merely because a count matches.

The existing Ubuntu WSL2 repository is the only project. Preserve Python3.12.3, Java17.0.21.0.3, PySpark4.3.0, NumPy2.2.6 and Py4J0.10.9.9. Existing setup evidence is in PROGRESS.md and configs/environment.yaml; runtime inventories are captured again only when needed for execution. No branch changes, installs, commit/push or author contact are authorized here.

## 2. Architecture and lifecycle

Use the guide's existing directory responsibilities; create each file only in its implementing ticket. No new parallel project, preprocessing pipeline or generic framework is needed.

| Responsibility | Future code/config location | Durable inputs/outputs |
|---|---|---|
| Shared ingestion and identity | `src/bda_arm/shared/ingestion.py`, `shared/config.py`; `configs/data_schema.yaml` | immutable raw CSV → `data/canonical/<artifact_id>/` |
| Shared grouping/severity | `src/bda_arm/shared/preprocessing.py`; `configs/category_mappings.yaml` | canonical → `data/categorical/<artifact_id>/` |
| Shared representations | `src/bda_arm/shared/transactions.py` | vocabulary, item arrays and one-hot under `data/transactions/<artifact_id>/` |
| Provenance/cache validation | `src/bda_arm/shared/artifacts.py` | `artifacts/manifests/raw_sources.json`, versioned output manifests |
| Shared count mathematics | `src/bda_arm/shared/metrics.py` | counts and metric fixtures; population IDs on every result |
| Original paper path | `src/bda_arm/reproduction/{resampling,apriori,car_rules,pruning}.py` | `data/paper_balanced/`, `artifacts/paper/{itemsets,raw_rules,pruned_rules}/` |
| Paper experiments | `experiments/reproduce_paper.py`, `experiments/paper_targets.yaml`; `configs/paper_reproduction.yaml` | `results/paper_reproduction/`, `visualizations/paper_reproduction/` |
| Proposed Spark extension, deferred | `src/bda_arm/extension/{spark_mining,regional_metrics,stability,selection}.py`; `experiments/run_extension.py`; `configs/stability_extension.yaml` | shared ORIGINAL item arrays → `artifacts/extension/`, `results/stability_extension/` |
| Tests and records | `tests/`, `logs/<run_id>/`, `docs/implementation_logs/` | scoped validation, run records, artifact registry and comparisons |

Paths in the guide's tree sometimes have stale S-step comments (for example Spark mining is S35 in the actual step descriptions, not S36). Use the numbered S01–S44 descriptions for step mapping and the tree for file responsibility; do not renumber either.

Add only minimal `src/bda_arm/__init__.py` and subpackage markers when code starts. Initially `PYTHONPATH=src` permits execution without package installation. Add README/pyproject only when packaging or documented entrypoints need them; do not recreate Git or scaffold extension placeholders. `docs/IMPLEMENTATION_PROTOCOL.md` is the final preparation contract. Later `docs/EXPERIMENT_PROTOCOL.md` records concrete artifact/config IDs and runs under this contract, not another general planning exercise.

## 3. Resource classes

All limits are [D-F] conservative laptop operating budgets, not measured algorithm guarantees. Before a writing/compute ticket, record current WSL available memory, root and `/mnt/c` free space. WSL virtual capacity alone is not host physical free space. Keep outputs in Ubuntu ext4; do not change WSL configuration or delete caches automatically.

| Class | Execution policy |
|---|---|
| R0 Inventory | streaming binary reads in1MiB chunks, one file at a time, negligible data-dependent RAM; no Spark |
| R1 Profiling/transform | one year and batch at a time, start10000 parsed rows/batch, one worker; reduce batch if RSS exceeds512MiB target, stop/review before2GiB process RSS |
| R2 Sampling/mining | one province/run at a time; no concurrent Spark; one numerical thread; preflight estimated peak plus copies; target<=2GiB RSS, stop/review at3GiB or WSL available<1GiB; wall-time budget30min per initial pilot, not a promise that full runs fit |
| R3 Future Spark | existing local[2], driver2g, shuffle4 initially; no full collect(), no concurrent pandas sampler; review total Python+JVM usage |

An initial run needs at least3GiB WSL available memory for R2, and storage headroom for projected output plus a12GiB host/root reserve (both relevant volumes checked); stop for resource review if unmet. R0/R1 may use a documented smaller output estimate while retaining headroom. These are guardrails, not an instruction to resize/move WSL. Exact storage estimates come from STEP-08/09; no new hardware audit is required. Each job records RSS/elapsed time/output bytes; an external supervisor or supported process limits enforce stopping when possible. Do not assume a Python loop can interrupt a C-level allocation before OOM.

For scale context only: a33573×132 float64 matrix occupies about33.8MiB. Distance/neighborhood buffers and Apriori candidate growth can be far larger. Estimate them separately. Never lower support, cap itemset length, truncate candidates or change category mappings to make a run fit silently. A stopped run is INCOMPLETE, never a valid empty result.

## 4. Execution workflow and stage contracts

Execution order: raw inventory → profiling → canonical schema → provincial subsets → attribute grouping → severity classification → one-hot → SMOTE-Tomek validity gate → Apriori → CARs → support/confidence/lift → pruning → published comparison. Shared metrics are implemented/tested before mining. CAR metrics are computed before confidence/lift filtering. S17 needs a provisional severity/Table I audit before S18; use the same severity helper later in S19, not duplicate preprocessing.

| Stage / guide | Inputs | Frozen settings / author distinction | Outputs and locations | Gate, validation and resources |
|---|---|---|---|---|
| Inventory S13/S14 | six existing annual files | [P]2019–2024 scope; [D-F]hash current bytes, unknown historical fields remain null | `artifacts/manifests/raw_sources.json`, registry | exactly six nonempty regular CSVs, expected year/file pairing, stable pre/post metadata, second hash verification; R0; U01 blocks exact identity only |
| Profiling S15 | verified raw manifest and raw files | [D-F]strict decoding and CSV parsing, no skip/repair/filter; UTF-8/BOM first, alternatives only with valid evidence | `results/dataset_profile.csv`, detailed JSON/category counts, DATA_DICTIONARY.md | parser record counts, schema/codec/dialect per year, malformed/error locations, occurrence/report dates, ID multiplicity, nulls/casualties; raw hashes unchanged; R1 |
| Canonical S16 | profile, explicit schema config | [D-F]preserve raw literals, source year/file/logical-record ordinal, occurrence fields and candidate event ID; no silent deduplication | `data/canonical/<id>/`, quality/reject reports | input rows=accepted+quarantined, provenance unique, explicit calendar/date errors, ID collisions audited; R1; actual schema required |
| Provincial subsets S17 | canonical records and reviewed aliases | [P]Bangkok/Chonburi/Nakhon Ratchasima; [D-F]aliases verified against source, not fuzzy matches | subset views/manifests; `results/paper_reproduction/table_i_comparison.csv` provisional | report all source province counts, selected/unselected/quarantined totals and duplicate event-ID review; do not force24037; R1 |
| Grouping S18/S19 | canonical fields and observed category profiles | [P]Table II factors/example codes; [D-F]explicit independent lookup, unknown policy below | `configs/category_mappings.yaml`, categorical Parquet and mapping audit | all raw distinct values dispositioned; no invented complete63→25/92→30 table; factor-preserving mapping required; R1; U03 exact route blocked |
| Severity S17/S19 | death/serious/minor counts | [D-F]complete nonnegative integer outcomes, fatal first, serious next, else minor/no injury | severity in categorical data; exclusion/mixed-case/Table I reports | mutually exclusive class, no person-row expansion, no silent zero imputation; R1; U04 author semantics unresolved |
| One-hot S20/S21 | grouped data and vocabulary | [D-F]eight predictors X, separate y; append one severity item only for mining, common deterministic tokens | `data/transactions/<id>/{vocabulary.json,items/,onehot/}` | item-array/one-hot parity, same population, null-factor masks, no label in X, actual dimensions vs132 reported; R1 |
| SMOTE-Tomek S24–S26 | per-province X/y and validated config | [P]SMOTE followed by Tomek; [D-F]float64, auto,k5,seed42,Tomek all, versions below | `data/paper_balanced/<run>/`, value audit and Table III comparison | diagnostic first; no fractions/invalid factors submitted to Apriori; per-province counts/retained indices; R2; U09 release gate |
| Apriori S27 | valid mining population incl.class item | [P]support grid; [D-F]mlxtend,max_len=None,low_memory=True, inclusive exact-count thresholds | `artifacts/paper/itemsets/<run>/`, count/length/runtime report | toy parity, downward closure, support=count/N, complete enumeration or INCOMPLETE; R2 |
| CARs S28 | complete frequent itemsets | [P]severity in RHS; [D-F]exactly one RHS severity, compound allowed, no severity LHS | `artifacts/paper/raw_rules/<run>/` at confidence levels with filter-stage labels | nonempty disjoint sides, canonical IDs, RHS variants separate; R2 |
| Metrics S22/S28 | n(A),n(B),n(A and B),N from same population | [D-F]joint support, conditional confidence and lift; no literal record-set OR | counts/full-precision metrics on each raw/pruned rule, metric validation JSON | bounds and count identities, null+reason for undefined denominators, rational threshold tests; R1/R2 |
| Pruning S29 | eligible CARs after confidence and lift | [P]same-LHS superset example; [D-F]deterministic dominance below | `artifacts/paper/pruned_rules/<run>/`, full rejection/dominator trace | exact example fixture, incomparable/tied/chain cases, no fit-to-target; R2 |
| Comparison S23/S30/S31 | source targets and actual run manifests | [P]printed targets retained; [D-F]compare signed/absolute differences and claim level | `results/paper_reproduction/paper_vs_ours.csv`, grid, RESULTS_REPORT.md | table/rule/population traceability,341/342 variants, no invented bars/results; R1; unresolved targets flagged |

## 5. Frozen independent decisions

### F01 Source parsing, identity and snapshot (U01)

The expected files are accident2019.csv, accident2020.csv, accident2021.csv, accident2022.csv, accident2023.csv and accident2024.csv under data/raw/trams_2019_2024/. These current six files are the working snapshot, not an asserted author snapshot. Manifest records relative POSIX path, filename year, bytes, SHA-256, source URL with provenance/evidence, known original name and acquisition date; unknown facts are null with an explanation. Current observation time is not a download date. Source ID is full lowercase SHA-256 of canonical JSON containing a list of objects with keys `year` (integer), `path` (repository-relative POSIX), `size_bytes` (integer), and `sha256` (lowercase hex), sorted by year then path. Canonical serialization is UTF-8, sorted object keys, separators comma/colon without extra spaces, literal Unicode and no NaN; exclude observation time/mtime from identity. A collection with different bytes gets a new ID, never silent replacement.

CSV codec/dialect is data-dependent evidence established in STEP-09, not an arbitrary frozen guess. Use strict decoding; never replacement characters or `on_bad_lines=skip`. Initially Python csv.reader(strict=True) with newline='' validates logical records, quoted newlines, header width and errors. Compare counts using a second independent parser once authorized packages exist; if unavailable at STEP-09 completion, retain a clearly stated independent-parser check pending before canonical release. Do not pretend wc-l is a second record parser. Profile all distinct factor values and count fields, preserving literal text and exact missing spellings. Store sorted category counts, not entire dataset copies. Preserve row order and provenance.

Canonical rows retain original values and parsed types, plus source logical-record ordinal (header excluded), raw source version, event ID if present, occurrence/report dates separately, and quality flags. No automatic deduplication. Distinct source records remain distinct with provenance; duplicate IDs are reported and paper-population release waits for a documented event-identity decision if they could count one event twice. Unidentified IDs do not justify merging feature-identical events. Year filename vs occurrence year disagreement is audited, never silently filtered. Invalid occurrence dates are quarantined from the paper population with reconciliation; canonical provenance remains retained.

### F02 Factors, grouping and category completeness (U02/U03/U06/U07)

Use Table II's eight predictors: time, road, month, vehicle, location, collision characteristics, cause, weather; severity is y. Region/year/event fields are metadata. The tenth-field claim remains unresolved. Missing predictors emit no ordinary token; explicit factor-missing masks accompany the data. Meaningful weather OTH is retained in the primary scenario; literal missing/null/blank and unknown unmapped values are distinct states. Only audited field-specific missing markers may be interpreted as missing; a generic global string replacement is prohibited.

Primary vehicle factor is the source first-vehicle category, supported by official metadata but independently selected as analysis policy. Preserve slash-combined source labels; do not assume a slash is a list delimiter. Cause uses the recorded main cause. One event produces one transaction; no explode of vehicle/cause lists. Any-present-vehicle sensitivity is separate.

Map known Table II definitions using reviewed source semantics. If complete author grouping remains unavailable, the frozen independent fallback is a lossless one-to-one category mapping for uncovered location/collision/vehicle/cause categories: feature-prefixed stable UTF-8 category IDs with raw-label lookup, explicitly marked `independent_identity_mapping_v1`. Do not assign a paper abbreviation to an unverified semantic equivalent. Do not force25/30 groups or132 columns. Any coarser semantic merge requires an evidence-backed mapping entry with review recorded in its implementation ticket, not another planning cycle.

Unmatched meaningful values must appear in the mapping audit and be explicitly included by the lossless fallback or excluded with a recorded reason before release. Uninterpretable road/weather categories may remain independent raw-category tokens, distinct from HIG/RUR/EXP/CLE/etc. This preserves information without pretending to reproduce unknown author groups. Full author-equivalent grouping remains blocked. Changes in mappings create new artifact/config IDs and invalidate affected outputs.

### F03 Time and date policy (U05)

Use occurrence date/time, not report date/time. Require explicit per-year format/calendar evidence from profiling; ambiguous calendar/timezone interpretations block temporal release. Keep civil local time without timezone conversion if no timezone is encoded; label timezone unknown rather than claiming observed UTC/ICT. Preserve source strings and seconds. The primary independent minute policy floors seconds and uses minute-of-day intervals: T1[0,180], T2[181,360], T3[361,540], T4[541,720], T5[721,900], T6[901,1080], T7[1081,1260], T8[1261,1439]. These operationalize the paper's displayed minute labels.

Explicit24:00:00 is treated as the displayed end of source day (T8), preserving original occurrence date/month for primary categories and recording a separately normalized next-day timestamp. Values24:xx other than24:00:00 are invalid. This is a declared convention, not author behavior. Sensitivity uses exact-second intervals [00:00,03:00],(03:00,06:00],...,(21:00,24:00], with zero at T1 and24:00 at T8; it retains seconds and allocates03:00:30 to T2. Test month/year rollover and the alternative next-day month for explicit24:00 only if such rows occur.

### F04 Severity and analysis population (U04/U06)

One analysis observation is an event/source record after identity review, not an expanded casualty. Require all three outcome fields observed as nonnegative integers; reject malformed/fractional/negative outcomes from labeled analysis. If deaths>0 → FATAL; else serious>0 → MAJOR; else → MINOR, including observed all-zero/no-injury events. Any aggregate casualty-total inconsistency, when a comparable total exists, is flagged and quarantined until interpreted. Mixed casualty classes follow priority in primary; counts of mixed classes are always reported. A complete-outcome mixed-severity-excluded variant measures sensitivity.

This stricter complete-outcome policy is an independent choice; report resulting exclusions before Table I comparison. Do not zero-fill unknown casualties, infer individual-level labels or adjust exclusions to hit paper counts. Unlabeled/quarantined records stay in canonical audits but not labeled mining denominators.

### F05 Vocabulary and one-hot validity (U08/U09)

Tokens are feature-prefixed, unambiguous and deterministically sorted; class tokens are SEVERITY_FATAL/MAJOR/MINOR. The predictor vocabulary is built once from selected, valid original three-province categorical records plus independently verified semantic definitions, with origin per token recorded. It is descriptive reproduction vocabulary, not an extension discovery-fitted vocabulary. Any future frequency-informed extension vocabulary must be fit only on discovery regions under S33.

Persist original item arrays and binary/bool one-hot, y separately, and an audit-only mining view with exactly one class token. Never include severity in sampler X. Require exactly one active category for observed single-valued factors, zero for explicitly missing factors, and no impossible cross-factor combinations; genuine multi-valued sensitivity factors use their own membership constraints. Compare predictor count and count-plus-three-classes with132; never fabricate dimensions. Shared views carry identical record IDs and row counts.

### F06 SMOTE-Tomek diagnostic and release gate (U09/U10)

Frozen independent reference: imbalanced-learn0.14.0 with scikit-learn1.6.1, ordinary SMOTE(sampling_strategy='auto',random_state=42,k_neighbors=5), TomekLinks(sampling_strategy='all',n_jobs=1), SMOTETomek with explicit subestimators and sampling strategy. X=float64, y separate. Per-province inputs sorted by stable source provenance before sampling; one numerical thread (`OMP_NUM_THREADS=1`, `OPENBLAS_NUM_THREADS=1`, `MKL_NUM_THREADS=1`, `NUMEXPR_NUM_THREADS=1`, set before numerical imports in the future process). Each class must have at least6 observations for k5; otherwise BLOCK that province rather than silently reducing k. Validate selected-version API behavior before execution. These are new settings, not recovered author settings.

Diagnostic sequence: validate X/y → SMOTE alone → audit generated X and class counts → Tomek all cleaning → audit retained indices, class counts and categorical validity. The staged implementation must match the explicitly configured composite SMOTETomek on a bounded fixture before provincial runs. Keep generated-row lineage when available; never invent parent indices not exposed by the sampler. Record original vs synthetic counts using validated staged bookkeeping, not class totals alone.

Audit all values for finiteness and exact0/1, plus factor cardinality/missing masks and semantic constraints. Synthetic missingness may not have defensible parent provenance; flag such cases and keep the release gate closed. Do not round, argmax, cast positive values to bool, drop invalid synthetic rows or change sampler to obtain a mining-ready mainline artifact. A minuscule floating deviation also fails the exact-binary release until investigated explicitly. Invalid output is diagnostic-only and cannot be loaded by Apriori.

Balanced-paper mining can proceed only if the complete retained population passes binary AND factor/semantic validity without unauthorized conversion, or an authoritative representation policy is recovered and reviewed as a versioned amendment. No general planning round is needed to report a failed gate. If it fails, complete the diagnostic/Table III comparison, mark balanced S27–S31 blocked, and offer the already specified unresampled independent comparator for separate execution approval. SMOTEN/duplication alternatives are optional separate methods, not substitutes frozen for the primary paper path.

### F07 Frequent itemsets and threshold arithmetic (U11/U12)

Candidate library: mlxtend0.23.4; full search max_len=None, low_memory=True, bool valid mining view including exactly one class token. No extra source feature constraints are imposed by default. Record all frequent itemsets so that arbitrary consequent partitions have their marginal supports. Low-memory mode changes execution, not the requested itemset set. Resource aborts must preserve an INCOMPLETE marker; incomplete itemsets cannot supply final rule comparisons.

[P] support grid {0.01,0.02,0.03,0.04}; confidence grid {0.4,0.5,0.6,0.7}. Primary [D-F] inclusivity is >=. Represent thresholds as decimal rationals: s=p/q accepts q*n_joint>=p*N; c=u/v accepts v*n_joint>=u*n_A. Strict variants use > in both comparisons. Never filter displayed rounded metrics. For library candidate generation use a conservative float lower bound no greater than the rational threshold, then exact-count postfilter; boundary fixtures must prove no equality-eligible itemset was lost. Recount accepted supports from the same population. Four confidence levels reuse each support-specific itemset artifact; no random or truncated length search. Higher supports may reuse complete lower-support counts after exact filtering with recorded lineage.

### F08 CAR family, metric definitions and lift (U13/U14/U19)

For every frequent union itemset, enumerate all proper disjoint nonempty antecedent/consequent partitions; exactly one severity item must be in RHS and none in LHS. Primary RHS may contain additional predictor items because published examples do. The strict single-severity-only RHS variant is a required policy sensitivity. Canonical rule ID includes sorted feature-prefixed sides; metric population and family IDs accompany outputs. Apriori transactions contain class items; sampler X does not.

Compute n_A, n_B, n_joint and N on the same named original/balanced population. Support=n_joint/N; confidence=n_joint/n_A; lift=n_joint*N/(n_A*n_B). When N=0 no mining run is valid; report empty input explicitly. Missing denominators produce null plus reason, not zero. Confidence must lie in[0,1]; n_joint<=min(n_A,n_B). Compound RHS uses support of the entire RHS, not only its severity item.

U19 is a recorded departure from the literal expanded numerator of equation(1), p5/28617: record-set OR is rejected as an operational count because it can make confidence>1. The joint itemset interpretation is coherent with co-occurrence prose and standard definitions. Do not run a literal-OR “sensitivity” or silently repair the quoted equation. Unknown author intent remains unresolved.

Save raw CARs after confidence, before lift; also save eligible-after-lift counts. Primary lift is strictly>1, evaluated with exact counts via n_joint*N>n_A*n_B before pruning. The no-lift-filter variant is a required policy sensitivity. “Raw count” comparison reports both filter stages because author stage naming is unknown.

### F09 Pruning and deterministic ties (U15)

Freeze conservative independent dominance: r2 dominates r1 iff antecedents are identical, RHS2 is a strict superset of RHS1, confidence2>=confidence1 and lift2>=lift1. A strict superset itself supplies strict improvement; equal metrics do not erase the superset. Exact duplicate rule sides are deduplicated separately with provenance. Compare full-precision ratios using integer cross-products where possible. Rules with different LHS, incomparable RHS or a lower required metric do not dominate.

Determine dominance against the complete immutable eligible set, not a mutating greedy traversal. Retain maximal nondominated rules; for each deletion choose a deterministic retained dominating representative (transitivity must be tested). Output order is confidence descending, lift descending, RHS length descending, then lexical LHS and RHS. Stable IDs decide any residual output-order tie. The paper only specifies part of this behavior; this comparator is [D-F], never attributed to authors.

Require fixtures for the published p5 example (confidence0.89, lift3.24 vs2.90), equal metrics, incomparable sides, different antecedents, duplicates and dominance chains. Mandatory alternate pruning policy requires strictly higher lift with the same other conditions. Superset-only pruning without metric guards remains optional and needs a separately approved sensitivity run.

### F10 Targets and numerical comparison (U16/U17/U18)

Machine targets must be transcribed from the existing verified ledger, retaining Table/page/row identity and original token strings; no full repeat visual audit. Spot-check any ambiguous changed transcription against the original page. Table I/III cells are integer targets; Table IV and Figure4 are different measures. Table IV counting unit stays unresolved: report distinct canonical LHS sets and distinct factor-signature sets separately rather than choosing the one that fits18. Figures2/3 unlabeled bars have no invented exact values.

Published numerical ledger:129033 national records,24037 selected derived from Table I,132 encoded dimensions; post-sampling Table III provincial totals13736/19000/33573; raw rule total16497; Results-derived pruned total12531, or12532 with Conclusion Bangkok MAJOR342 instead of Results341. Guide12030 remains an unsupported aggregate. Compare each contested target independently with a discrepancy flag; do not choose a target based on current output.

Compare 30 published rules by canonical sides and population/scenario, with a missing-rule reason. Counts require integer equality for an equality claim. For printed decimal metrics with d decimal places, report rounding compatibility at half of10^-d plus a1e-12 computational allowance; distinguish this display-level compatibility from bitwise numeric equality. Preserve source precision and conflicts; do not demand inconsistent example rows match simultaneously. Report signed/absolute differences, missing/evaluable status and upstream hypotheses, not classification accuracy or causality.

## 6. Finite sensitivity protocol

Mandatory means comparison required before claiming robust independent reconstruction, once prerequisite data and a separately approved compute budget exist. It does not authorize all runs now. If balanced data fails U09, no balanced downstream sensitivity is run; mark it NOT_EVALUABLE and optionally apply representation-independent policies to the separately approved unresampled comparator. One factor changes per variant; no Cartesian product of all alternatives.

| ID | Scope | Fixed alternative / trigger | Budget and interpretation |
|---|---|---|---|
| V1 | severity | exclude mixed-severity events with otherwise complete outcomes | required preprocessing count audit; downstream only if changed population is approved |
| V2 | time | exact-second boundaries rather than flooring; explicit24:00 next-day month additionally if present | required boundary/count audit if affected rows exist |
| V3 | OTH | remove meaningful OTH token, retaining records | required dimension/itemset policy contrast when OTH exists |
| V4 | vehicles | positive per-type counts rather than first vehicle, without row multiplication | conditional required when dictionary/schema supports distinct involved counts; affects factor cardinality |
| V5 | sampler stochasticity | seeds0,1,2 at k5 plus seed42 at k3; primary seed42/k5 | max4 additional diagnostics per province; defer until one provincial pilot fits; no seed fitting |
| V6 | thresholds | strict support/confidence > using exact counts | required; reuse sufficiently inclusive complete itemsets/rules |
| V7 | RHS | exactly one severity and no other RHS items | required; reuse complete compound-family candidate enumeration |
| V8 | lift | no lift filtering, retain flags | required; reuse pre-lift CARs |
| V9 | pruning | require strictly larger lift for superset dominance | required; reuse raw eligible rules |
| V10 | sampler family | SMOTEN+explicit cleaning or duplication balancing | optional, not frozen as primary; separate method/config/approval required |

Initial mainline pilot: Chonburi, support0.01, confidence0.4, deterministic settings above. Begin a bounded sampler representation fixture before any full province. Complete3 provinces×4 supports×4 confidences=48 analysis combinations only after the pilot passes representation/resource gates and the full experiment is authorized. Itemsets are reused; this is not48 independent sampler executions. Generate one balanced artifact per province/seed/config and reuse it. Diagnostic Table III differences are reportable even if mining is blocked.

## 7. Package and compatibility plan

No package was installed, no resolver simulation was run and requirements.lock remains unchanged. Exact versions below are reviewed candidates for future dependency approval, not a newly validated executable lock and not historical author versions. Older bounded releases are selected for a controlled reconstruction with the preserved NumPy2.2.6; they are not recommendations to upgrade to latest.

| Package | Candidate | First actual need | Evidence / remaining compatibility check |
|---|---|---|---|
| Python / Java / NumPy / PySpark / Py4J | preserve3.12.3 /17.0.21.0.3 /2.2.6 /4.3.0 /0.10.9.9 | already present; no Spark needed for paper path | current recorded config; no reinstall/upgrade |
| pandas |2.2.3 | independent-parser parity/canonical typed batches, STEP-10 at latest | [release metadata](https://pypi.org/pypi/pandas/2.2.3/json), [release source](https://raw.githubusercontent.com/pandas-dev/pandas/v2.2.3/pyproject.toml): Python>=3.9; Python3.12 NumPy>=1.26.0; NumPy2.2.6 meets declared floor |
| pyarrow |19.0.1 | streaming Parquet canonical output, STEP-10 | [release files](https://pypi.org/project/pyarrow/19.0.1/): CPython3.12 manylinux x86_64 wheels listed; check glibc/wheel/NumPy2 import and Parquet round trip |
| PyYAML |6.0.2 | YAML schema/mappings and run configuration, STEP-10 | [release metadata](https://pypi.org/project/PyYAML/6.0.2/): Python>=3.8,3.12 classifier; validate safe loading/schema types |
| pytest |8.3.5 | broader pipeline tests, STEP-10; stdlib unittest suffices STEP-08/09 | [release metadata](https://pypi.org/project/pytest/8.3.5/):3.12 classifier; check actual interpreter/plugin isolation |
| scikit-learn |1.6.1 | SMOTE neighbor support, STEP-16 | [release source](https://raw.githubusercontent.com/scikit-learn/scikit-learn/1.6.1/pyproject.toml): Python>=3.9, declared numerical/joblib/threadpool dependencies; verify NumPy2 wheel import |
| imbalanced-learn |0.14.0 | explicit sampler diagnostic, STEP-16 | [release source](https://raw.githubusercontent.com/scikit-learn-contrib/imbalanced-learn/0.14.0/pyproject.toml): Python>=3.10, NumPy>=1.25.2,<3, SciPy>=1.11.4,<2, sklearn>=1.4.2,<2; selected candidates satisfy declared ranges |
| mlxtend |0.23.4 | Apriori, STEP-17 | [release JSON](https://pypi.org/pypi/mlxtend/0.23.4/json): sklearn>=1.3.1 and pandas/NumPy/SciPy/matplotlib/joblib dependencies; no Requires-Python bound, so3.12 API/import fixture is mandatory |
| matplotlib |3.10.1 | mlxtend dependency at STEP-17 even before plotting; plots STEP-20 | [release metadata](https://pypi.org/project/matplotlib/3.10.1/): Python>=3.10; use headless Agg; no GUI process |
| SciPy |1.15.2 | sklearn/imbalanced-learn at STEP-16 | [release metadata](https://pypi.org/project/scipy/1.15.2/), [source](https://raw.githubusercontent.com/scipy/scipy/v1.15.2/pyproject.toml): verify selected wheel, numerical bounds and NumPy2 import; not merely an implicit unpinned dependency |

Before the first needed installation: inspect installed distribution metadata; construct a constrained resolver/dry-run report preserving the existing Python/Java runtime and NumPy/PySpark/Py4J versions; review all transitive exact pins (including scipy,joblib,threadpoolctl,dateutil,tzdata,pytz,matplotlib and pytest dependencies), release-wheel hashes and available Linux CPython3.12 wheels. Record any conflict rather than upgrading NumPy/Spark/Java. Request dependency approval with concrete lock diff and demonstrated need; network/installer actions follow platform approval rules. No unrestricted pip upgrade, source compilation or heavy extra is authorized. Reject an incompatible candidate and record a narrowly scoped substitution with evidence; this is dependency validation, not another methodology planning round.

After approved installation: pip check, import/version inventory, small pandas/Arrow parity/Parquet fixture and, when relevant, sampler/Apriori fixtures; freeze actual tested environment and hash the updated lock before data runs. Until then, package compatibility is DECLARED-METADATA-REVIEWED / RUNTIME-UNVERIFIED. STEP-08 and stdlib-first STEP-09 do not wait for packages. Historical Spark smoke-test reports are not re-executed for paper preparation.

## 8. Artifact and experiment reproducibility contract

- Every artifact manifest records protocol ID, producer module/version/hash, Git HEAD AND hashes of relevant dirty/untracked source/config files, source/upstream IDs, full settings with P/D/U origin, schema, row counts, validation result, output file hashes and creation UTC time. Git HEAD alone is insufficient in this currently dirty tree.
- Configuration bytes are retained verbatim and SHA-256 hashed; validated canonical JSON provides a separate semantic fingerprint (UTF-8, sorted keys, explicit nulls, no NaN, fixed separators). Token lists/category mappings and row order are versioned. Runtime metadata/time is not part of a deterministic scientific content ID.
- Store datasets in versioned directories, write via temporary sibling plus validated completion record, and prohibit overwriting a different fingerprint. Directory identity hashes a sorted per-part path/size/SHA-256 manifest plus schema, not filesystem enumeration order. File-byte hashes and logical row/content equivalence are different checks: Parquet writer metadata/compression/part order can differ without changed values.
- A raw/schema/mapping change invalidates all dependent transforms; sampler changes invalidate balanced and later paper results only; RHS/confidence/lift/pruning changes reuse valid itemsets where mathematically sufficient. Reject stale caches, unvalidated outputs and INCOMPLETE runs. Itemset reuse at a higher support needs a complete lower-support superset and exact filtering.
- Capture per-run configuration, input artifact IDs, CLI, start/endUTC, environment/lock hash, seeds, class/vocabulary dimensions, counts before/after each filter, runtime/RSS/output bytes, logs and exceptions. Preserve original and synthetic populations separately. No numeric field is populated as observed until execution evidence exists.
- Set sampler seed42, stable source ordering, n_jobs1 and numerical thread limits for independent sampling; record these settings. No random seed is needed for deterministic hashing/profiling. Seed0/1/2 variants are predeclared, not searched until a target fits. Floating backends can still vary; compare canonical sets/counts and declared numeric tolerances rather than promising cross-platform bitwise equality.
- Source manifests live under ignored artifacts/ per existing .gitignore. Record manifest ID, six file hashes and provenance limitations in docs/ARTIFACT_REGISTRY.md so scientific evidence remains reviewable if local generated files are not committed. Never commit raw/generated large data; publishing any selected small artifact is a separate approval.
- Stage validation reports and comparisons live in results/ with hashes in the registry. Every executed BDA step updates its16-field implementation log and PROGRESS.md; scientific decisions update DECISION_LOG.md without erasing history. Human documentation remains English.

## 9. Ordered implementation tickets

The following are actionable future scopes, not permission to execute them all. Each ticket includes its code/config scope; no other files are changed without need and authorization. Every ticket updates PROGRESS.md, its own `docs/implementation_logs/BDA-STEP-XX_<TITLE>.md`, and ARTIFACT_REGISTRY.md when producing durable artifacts. Additional documentation below is ticket-specific. Test fixtures are synthetic; never copy raw rows into committed tests.

### BDA-STEP-08 — Source inventory and SHA-256 provenance manifest

- Guide: S13 presence/provenance completion, S14; minimal S12 package markers only, no Git initialization.
- Inputs: six raw CSVs, existing ignore/environment rules and this protocol; known source metadata in DECISION_LOG.md.
- Create source: `src/bda_arm/__init__.py`, `src/bda_arm/shared/__init__.py`, `src/bda_arm/shared/artifacts.py`; `tests/test_artifacts.py` (stdlib unittest). No pyproject, config framework or third-party imports needed.
- Dependencies: existing Python only; verify branch/status, source paths and storage; no U09/U13/U15 gate.
- Outputs: `artifacts/manifests/raw_sources.json`; registry entries. Stream each immutable file; record pre/post stat, exact SHA-256,bytes,year,path and null unknown acquisition facts; second independent SHA-256 pass verifies manifest values. No content parsing or redownload.
- Tests/acceptance: known byte-vector hash, sorted deterministic source ID independent of observation time, missing/extra/year-mismatched files rejected, symlink/out-of-root paths rejected, source change during read aborts, existing different manifest not overwritten, identical rerun safely verified. All six hashes reproduce and raw metadata unchanged. Do not alter source names to satisfy inventory.
- Documentation: create/update `docs/ARTIFACT_REGISTRY.md` with full six-hash ledger and provenance gaps; STEP-08 log and PROGRESS.md.
- Blockers: only file access/missing files/changed files/unsafe output collision or storage failure; historical author snapshot absence is recorded, not an execution blocker.

### BDA-STEP-09 — CSV encoding, schema and year-wise record profiling

- Guide: S15.
- Inputs: verified raw_sources.json plus six CSVs.
- Source: create `src/bda_arm/shared/ingestion.py` profiling CLI and `tests/test_ingestion.py`; reuse artifacts.py verification. Standard-library csv/codecs/collections/json first.
- Dependencies: STEP-08 validated manifest. No pandas or Spark required for initial strict profiling.
- Outputs: `results/dataset_profile.csv`, `results/dataset_profile_details_<source_id>.json`, sorted category/count reports and parser diagnostics; profile manifest. Count logical records, invalid widths, date field patterns, province/ID/casualty fields and candidate missing tokens; no canonical transformations yet.
- Tests/acceptance: BOM/Thai decoding, quoted commas/newlines, invalid bytes, malformed quoting, duplicate headers, inconsistent widths, empty input; no silent row skips. Compare national129033 only as a target, report differences. Rehash source files. Record second-parser check as pending if pandas absent; it must pass at STEP-10 before canonical release.
- Documentation: create DATA_DICTIONARY.md with observed schemas, parser settings and year/file coverage vs occurrence coverage; common records/registry.
- Blockers: undecidable codec/dialect or malformed structure blocks affected file's trusted profile/canonicalization, not the other files' diagnostic inventory.

### BDA-STEP-10 — Canonical schema and event identity

- Guide: S16 plus scoped S09/S11 dependency verification where needed.
- Inputs: STEP-09 profile/raw manifest and raw files.
- Source/config: extend ingestion.py, create shared/config.py and configs/data_schema.yaml; add identity/schema fixtures to test_ingestion.py. pandas2.2.3,pyarrow19.0.1,PyYAML6.0.2 and pytest8.3.5 require prior dependency approval; lock/environment edits only if explicitly authorized with that ticket.
- Dependencies: strict profile and independent-parser parity. Validate calendar/format/types from actual schema. No broad repeat audit.
- Outputs: `data/canonical/<id>/` batched Parquet, provenance/duplicate/quality audit and manifest.
- Acceptance: input=accepted+quarantined; missing/duplicate event IDs and year boundaries explicit; no silent dedup/filter, source record identity stable, round trip preserves Thai literals/count types; invalid rows have reasons. Blocking duplicate-event ambiguity stops paper-population release only.
- Documentation: DATA_DICTIONARY.md, schema/mapping decision evidence where newly supported, common records.
- Blockers: unapproved dependencies, parser disagreement, unsupported schema/calendar assumptions or broken provenance; event-duplicate ambiguity blocks release of the affected paper population.

### BDA-STEP-11 — Provincial subsets and provisional Table I audit

- Guide: S17.
- Inputs: canonical artifact and Table I ledger.
- Source/config: extend shared/preprocessing.py (create), data_schema.yaml province aliases; create tests/test_preprocessing.py. Implement severity helper once under F04 for this audit, reuse in STEP-13.
- Dependencies: STEP-10 validation; source-supported province aliases and casualty semantics.
- Outputs: per-province subset manifest, input/exclusion reconciliation and provisional table_i_comparison.csv; do not duplicate entire canonical dataset unnecessarily.
- Acceptance: exact filters for three named provinces, other provinces counted, no outcome row expansion, mixed/unknown/zero cases tested; observed/target cells distinguished. Reconciliation success does not require matching paper totals.
- Documentation: DATA_DICTIONARY.md; common records; unknown author unit remains U04.
- Blockers: ambiguous aliases/count fields or unresolved event duplicates; numeric mismatch alone is a reportable finding.

### BDA-STEP-12 — Versioned attribute mappings and missing-category policy

- Guide: S18.
- Inputs: distinct categories/profile, canonical schema, Table II and F02/F03.
- Source/config: configs/category_mappings.yaml; extend preprocessing.py/tests/test_preprocessing.py.
- Dependencies: STEP-11 audit and actual raw-value dictionary; no invented author lookup.
- Outputs: complete raw-value disposition table and mapping/config manifest; independent identity fallback entries where full grouping unknown; boundary audit.
- Acceptance: every meaningful observed label included with provenance or explicitly excluded, time interval fixtures and24:00 policy pass, missing vs OTH distinct, no arbitrary merges to25/30. Record factor cardinalities and fidelity limits.
- Documentation: DATA_DICTIONARY.md; supported final mapping decisions in DECISION_LOG.md; common records.
- Blockers: uninterpretable value can remain explicitly unmatched until reviewed; author-exact maps remain blocked but lossless independent mappings may proceed under the frozen contract.

### BDA-STEP-13 — Grouped categorical data and severity validation

- Guide: S19 with S17 final reconciliation.
- Inputs: canonical/subset/mapping manifests.
- Source/config: extend preprocessing.py/config validation and preprocessing tests; reuse the severity helper from STEP-11.
- Dependencies: STEP-12 mappings and resolved source-field semantics.
- Outputs: data/categorical/<id>/, mapping/missingness/severity audit, final scenario-specific Table I comparisons.
- Acceptance: one record/event after identity review, eight grouped factors, one exclusive class when eligible, all exclusions reconciled, no explode, raw literals traceable; required V1/V2 count audits where applicable.
- Documentation: DATA_DICTIONARY.md, common records; no claim independently grouped labels are author-exact.
- Blockers: missing severity fields, contradictory event identity or unreviewed category dispositions stop affected labeled release.

### BDA-STEP-14 — Common vocabulary and transaction representations

- Guide: S20/S21.
- Inputs: categorical artifact/mapping.
- Source: shared/transactions.py and tests/test_transactions.py.
- Dependencies: validated STEP-13 population and categorical semantics.
- Outputs: vocabulary.json, items/ and onehot/ under data/transactions/<id>/, masks and dimensional audit.
- Acceptance: same IDs and rows across views, unique sorted tokens, class excluded from X and appended once in mining view, factor validity, OTH/missing masks, actual dimensions vs132; round-trip reconstruction exact.
- Documentation: DATA_DICTIONARY.md, common records.
- Blockers: unmatched meanings or view mismatch; missing author132 is a fidelity limit, not a reason to pad columns.

### BDA-STEP-15 — Metrics, target fixtures and concrete run configuration

- Guide: S22/S23/S24/S25.
- Inputs: verified transactions, existing visual target ledger and this protocol.
- Source/config: shared/metrics.py, configs/paper_reproduction.yaml, experiments/paper_targets.yaml; tests/test_reproduction.py; reuse config/artifacts helpers.
- Dependencies: STEP-14 validation. Serialize frozen choices, actual artifact/version IDs and finite sensitivities; do not reopen general methodology planning.
- Outputs: metric/threshold fixtures, machine target audit, paper_input_<run>.json and validated run config; no experiment yet.
- Acceptance: manual joint-count/undefined/OR-counterexample fixtures, inclusive/strict boundaries,30 target rules and Tables I–VII/Figures1–4 accounted for,341/342 retained, raw/pre-lift stages named, population isolation and no class leakage.
- Documentation: create EXPERIMENT_PROTOCOL.md as executable run-record companion, update relevant scientific docs only for supported observations, common records.
- Blockers: incorrect count arithmetic, population/schema mismatch or target transcription ambiguity; investigate affected source row only.

### BDA-STEP-16 — SMOTE-Tomek diagnostic and release validation

- Guide: S26.
- Inputs: STEP-15 input/config and original X/y.
- Source: reproduction/__init__.py, reproduction/resampling.py; extend test_reproduction.py.
- Dependencies: explicit approved scientific-package additions, valid transaction population and bounded resource pilot; author settings still unknown.
- Outputs: sampling/cleaning audit, Table III comparison and diagnostic balanced artifact manifest. Release status VALID_FOR_MINING or DIAGNOSTIC_ONLY; invalid output remains isolated.
- Acceptance: staged/composite sampler fixture parity, finite values, exact binary+factor validity, class/retained-index reconciliation, stable seed/order, no severity in X. No silent repair. Apply budget gate before province runs and before V5 extras.
- Documentation: record U09 observation without inventing author handling; common records and EXPERIMENT_PROTOCOL.md.
- Blocker: failure of synthetic transaction validity blocks balanced STEP-17 onward. Stop that branch and report; optional unresampled comparator uses the frozen policy under separate implementation approval, with no new general planning task.

### BDA-STEP-17 — Apriori frequent itemsets

- Guide: S27.
- Inputs: VALID_FOR_MINING balanced artifact or separately approved ORIGINAL_UNRESAMPLED comparator, config and vocabulary.
- Source: reproduction/apriori.py; extend reproduction tests; candidate mlxtend/matplotlib additions require approval.
- Dependencies: STEP-15 metric/config fixtures; STEP-16 balanced release gate for mainline. Comparator bypasses resampling, never its validity label.
- Outputs: support-specific itemsets/counts/length profiles and manifests under artifacts/paper/itemsets/<run>/.
- Acceptance: manually counted toy parity, exact boundary cases/downward closure/count-N, no max length cap, complete/incomplete status, budget enforcement and source population ID; class item included for CAR mining.
- Documentation: common records; resource failure counts as incomplete, not no rules.
- Blockers: invalid transactions or candidate explosion beyond budget; do not change support secretly.

### BDA-STEP-18 — CAR generation and rule metrics

- Guide: S28.
- Inputs: complete itemset artifact, population counts, approved policy config.
- Source: reproduction/car_rules.py; reproduction fixtures.
- Dependencies: STEP-17 complete artifact and STEP-15 validated metrics.
- Outputs: raw/pre-lift and eligible/post-lift CARs with family IDs/counts under artifacts/paper/raw_rules/<run>/.
- Acceptance: complete proper partitions, exactly one RHS severity/no LHS severity, strict/compound family distinction, joint and compound-RHS marginals correct, confidence bounds and V6/V7/V8 policies traced.
- Documentation: common records and experiment protocol observations.
- Blockers: missing subset counts or invalid rule metrics; no approximation of unobserved support.

### BDA-STEP-19 — Deterministic redundancy pruning

- Guide: S29.
- Inputs: eligible CARs and F09 policy.
- Source: reproduction/pruning.py; published-example/tie/chain fixtures.
- Dependencies: STEP-18 validation; no need to recover missing author comparator to implement the labeled independent one.
- Outputs: artifacts/paper/pruned_rules/<run>/ with complete raw-to-retained mapping and deletion reasons.
- Acceptance: published example retained/deleted as specified, deterministic order, no deletion without a valid dominator, incomparable rules retained, chain representative exists, primary vs V9 variant labeled. Compare counts without tuning comparator.
- Documentation: common records and pruning fidelity limit.
- Blockers: fixture failure or missing full candidate set;341/342 is a target ambiguity, not an algorithm blocker.

### BDA-STEP-20 — Sequential experiment matrix and numerical reproduction assessment

- Guide: S30/S31, paper-only portion of S42.
- Inputs: validated caches/config/target ledger and STEP-16–19 results.
- Source: experiments/reproduce_paper.py; integration additions to test_reproduction.py; plots kept under the guide's paper results responsibility, no duplicate transformation script.
- Dependencies: valid pilot and separate full-run approval; required policy sensitivities run sequentially with shared artifacts. Balanced branch stays blocked if U09 fails.
- Outputs: threshold_grid.csv, paper_vs_ours.csv, rule matching/errors and report/figures under paper_reproduction paths;48 mainline analysis cells if fully evaluable.
- Acceptance: each completed cell references config/population/validation; absent/blocked/incomplete cells explicit, printed-precision comparisons correct, target conflicts retained, no causal/classifier claims; verify a representative deterministic rerun.
- Documentation: RESULTS_REPORT.md, PAPER_ANALYSIS.md only for actual comparison evidence, common records.
- Blockers: invalid upstream release, incomplete search, resource budget or experiment authorization; discrepancies themselves are scientific results and do not mandate count fitting.

## 10. Complete Master Guide mapping and deferred extension

| Guide range | Status / execution owner |
|---|---|
| S01 | STEP-04 specification; STEP-05 visual V01 evidence complete |
| S02 | STEP-06 investigation/classification complete; STEP-07 freezes independent policies without resolving historical unknowns |
| S03–S08 | existing setup; preserve it, perform only ticket-needed runtime/resource checks |
| S09–S11 | initial Spark lock/config exists; future package compatibility/install approvals integrated at actual need, no automatic reinstall |
| S12 | existing Git/ignore verified; minimal source package lifecycle starts STEP-08, no repo recreation |
| S13/S14 | six files already present; STEP-08 provenance manifest completes audit-ready acquisition evidence, not historical author equivalence |
| S15 | STEP-09 profiling; second-parser parity completes at STEP-10 if unavailable earlier |
| S16 | STEP-10 canonical schema |
| S17 | STEP-11 provincial/provisional severity audit, finalized STEP-13 |
| S18/S19 | STEP-12 mappings; STEP-13 materialization/severity |
| S20/S21 | STEP-14 vocabulary/representations |
| S22–S25 | STEP-15 counts/targets/concrete configuration/input validation; STEP-07 is the preparation contract, not fabricated completed outputs for S22–S25 |
| S26 | STEP-16 sampler and categorical validity diagnostic/release |
| S27/S28/S29 | STEP-17 itemsets / STEP-18 CARs / STEP-19 pruning |
| S30/S31 | STEP-20 matrix/comparison, with explicit blocked stages if necessary |
| S32 | later original-paper assessment plus related-work/novelty verification; no claim novelty is already established |
| S33/S34 | later discovery-only regional split/candidate policy and valid ORIGINAL item-array/resource gate |
| S35/S36 | later Spark FP-Growth then extension single-severity RHS candidates |
| S37/S38/S39 | later per-region counts, validated stability formula and selection |
| S40/S41 | later untouched held-out evaluation, fair budgets/baselines/ablations |
| S42 | paper plotting portion STEP-20; extension analysis later after actual results |
| S43/S44 | final integration/independent rerun and research handoff after relevant branches, not claimed complete by this freeze |

No operational ticket IDs beyond STEP-20 are assigned now. Extension begins only after shared ORIGINAL artifacts are valid, S31 assessment/limitations documented, and S32 novelty/prerequisites are reviewed under its eventual authorization. A blocked balanced reconstruction can yield an honest S31 limitation assessment; it must not be fabricated as successful reproduction. Extension requires its own approved method/folds, candidate budgets and stability statistic; this paper protocol does not invent those. No synthetic balanced data is used as raw regional prevalence and no held-out-region frequency is used to tune discovery vocabulary/selection.

## 11. Luna coding handover and first exact task

Owner approval is still required to start BDA-STEP-08. No further general planning round is proposed. After approval, Luna reads AGENTS.md, PROGRESS.md and this protocol, checks current Git state, and implements only the STEP-08 scope above. Later tickets are a backlog, not blanket authorization.

Required first entrypoint contract (future commands, not run in STEP-07):

```bash
PYTHONPATH=src .venv/bin/python -m bda_arm.shared.artifacts inventory --raw-dir data/raw/trams_2019_2024 --output artifacts/manifests/raw_sources.json
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p test_artifacts.py
```

The entrypoint must fail closed on wrong file set/source mutation/output conflict and never open CSVs in write mode. Create no profiling/preprocessing code in STEP-08. Use JSON/argparse/hashlib/pathlib and stdlib testing; no package install, Spark invocation, branch mutation or automatic commit. Finish by showing the six verified hashes, manifest source ID, tests, exact changed files, git diff --check and status, then wait for STEP-09 authorization.

Readiness: STEP-08 READY NOW; STEP-09 READY AFTER STEP-08 manifest validation. U09/U13/U15 do not block either. Later schema/mapping decisions are finalized from actual data within their coding tickets. Balanced mining remains explicitly gated. This ends preparation; the next authorized work is implementation rather than another audit/planning cycle.
