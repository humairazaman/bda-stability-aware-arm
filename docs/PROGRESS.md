# BDA Stability-Aware ARM — Progress Tracker

Last updated: 29 November 2026, BDA-FINAL-CLOSEOUT (final closeout and non-research integrity audit).
Initial setup date: 11 November 2026.

## Final closeout status — 29 November 2026

The original-paper independent reconstruction (BDA-STEP-01–16) and the Spark stability-aware extension (S32–S44) are complete within their documented independent-reconstruction scope. Registered sensitivities, 2025 validation, 2026 partial-YTD validation, the initial spatial × temporal audit, and matched-window 2025/2026 validation have recorded outputs and verification evidence. This does **not** establish author-exact reproduction, prospective timing for 2026, statistical significance, causal effects, or external generalization. The matched-window classification covers 190 locked rules: 47 regionally and temporally stable, 5 regionally stable but temporally unstable, 36 regionally unstable but temporally stable, 36 unstable on both axes, and 66 with insufficient temporal evidence. The temporal totals are 83 stable, 41 unstable, and 66 insufficient. 2026 remains `PARTIAL_YTD_JAN_OCT_2026`.

Closeout evidence and claim boundaries are consolidated in [FINAL_PROJECT_CLOSEOUT.md](FINAL_PROJECT_CLOSEOUT.md); the operational audit is [BDA-FINAL-CLOSEOUT.md](implementation_logs/BDA-FINAL-CLOSEOUT.md). The extension's append-only Word record is `stability_aware_extension/EXTENSION_MASTER_PROGRESS.docx`. Existing failed/incomplete run records remain preserved as historical evidence.

The entries below that describe the extension as not started are **historical snapshots as of BDA-STEP-15 / 17 November 2026**, not current status.

## Current stage and evidence policy

As at BDA-STEP-15 (17 November 2026), authorized operational work through that step was complete within its recorded scope. The final independent reconstruction report audited the 149,906-row source profile, 23,862 exact-province records, 10,656-row frozen mining population, 240/240 unresampled grid cells, and 480/480 ROS sensitivity cells. The invalid categorical SMOTE-Tomek diagnostic remains unmined. Author-exact reproduction remains blocked by unresolved U01–U19 evidence and target inconsistencies. At that historical checkpoint Master Guide S32 and the Spark extension had not started; subsequent extension steps are recorded in the closeout and extension progress document.

The following paragraph is a preserved **historical STEP-12 status snapshot**, superseded by the later STEP-13–15 entries below: Environment setup and STEP-11 preprocessing remain complete within their recorded scopes. BDA-STEP-12 implemented S26–S28: the 10,656 eligible source-record transactions were audited; per-province SMOTE-Tomek diagnostics failed categorical validity and were not mined; complete Apriori/CAR analyses ran on the separately labeled original unresampled independent-reconstruction population. Exact paper equivalence remains blocked. Pruning and the full support/confidence grid have not started; the Spark stability-aware extension has not started. S01, V01, S02 and the STEP-07 protocol freeze retain their bounded statuses. Author-evidence gaps remain unresolved.

VERIFIED means supporting evidence exists for the stated scope. A historical success report is not a newly executed test. Operational BDA-STEP-XX records describe audits, configuration, and implementation activity; Master Guide S01–S44 retain their original scientific/engineering meanings. Completing BDA-STEP-01 does not complete S01.

## Operational history

| Operational step | Status and evidence | Record |
|---|---|---|
| BDA-STEP-01 | VERIFIED: read-only audit; environment inventory and file presence checked; remote/scientific limits retained | [Repository audit](implementation_logs/BDA-STEP-01_REPOSITORY_AUDIT.md) |
| BDA-STEP-02 | VERIFIED: AGENTS.md configured and re-read; remained untracked | [Instruction configuration](implementation_logs/BDA-STEP-02_AGENTS_CONFIGURATION.md) |
| BDA-STEP-03 | Completed documentation reconciliation; protected-file/raw-metadata checks passed in conversation | Reconciliation record below and STEP-03 conversation |
| BDA-STEP-04 / S01 | Initially PARTIAL; visual limitation resolved by STEP-05; scientific issues remain OPEN | [Requirement matrix record](implementation_logs/BDA-STEP-04_PAPER_REQUIREMENT_MATRIX.md) |
| BDA-STEP-05 / V01 | VERIFIED: all local PDF pages viewed; Tables I–VII, Figures 1–4 and equations inspected; scientific contradictions remain OPEN | [Visual verification record](implementation_logs/BDA-STEP-05_PDF_VISUAL_VERIFICATION.md) |
| BDA-STEP-06 / S02 | COMPLETE / VERIFIED for bounded investigation and classification: 19 issues, evidence ledger, proposed reconstruction package and ten implementation gates | [Methodology blockers record](implementation_logs/BDA-STEP-06_METHODOLOGY_BLOCKERS.md) |
| BDA-STEP-07 | VERIFIED for final preparation: independent protocol, resource/dependency gates, STEP-08–20 tickets and Luna handover; no implementation | [Implementation freeze record](implementation_logs/BDA-STEP-07_IMPLEMENTATION_FREEZE.md) |
| BDA-STEP-08 / S13–S14 | VERIFIED: exact six-file inventory and current-byte SHA-256 manifest | [Source provenance record](implementation_logs/BDA-STEP-08_SOURCE_PROVENANCE.md) |
| BDA-STEP-09 / S15 | VERIFIED: strict CSV encoding, counts, missingness, and schema profile | [CSV profiling record](implementation_logs/BDA-STEP-09_CSV_PROFILING.md) |
| BDA-STEP-10 / S16 | VERIFIED for source-preserving canonicalization, row/count/hash validation, and bounded ID audit; event identity unresolved | [Canonical ingestion record](implementation_logs/BDA-STEP-10_CANONICAL_INGESTION.md) |
| BDA-STEP-11 / S17–S25 | VERIFIED for bounded independent provincial/category/severity/transaction preprocessing and validation; paper-method equivalence BLOCKED | [Paper preprocessing record](implementation_logs/BDA-STEP-11_PAPER_PREPROCESSING.md) |
| BDA-STEP-12 / S26–S28 | VERIFIED for input/exclusion audit, per-province SMOTE-Tomek diagnostic, and complete Apriori/CAR on the valid original unresampled baseline; synthetic mining BLOCKED by invalid fractional one-hot values; exact paper equivalence BLOCKED | [SMOTE-Tomek, Apriori and CAR record](implementation_logs/BDA-STEP-12_SMOTE_APRIORI_CARS.md) |
| BDA-STEP-13 / S29–S31 | VERIFIED for independent F09 pruning, complete 240-cell unresampled threshold grid, comparisons and indexed outputs; author-exact reproduction BLOCKED | [Rule pruning and threshold grid](implementation_logs/BDA-STEP-13_RULE_PRUNING_GRID.md) |
| BDA-STEP-14 / S26–S31 sensitivity crosswalk | VERIFIED for SMOTE validity audit, 8,928-row M/D recovery sensitivity, two valid ROS branches, complete 480-cell grid and 271 indexed outputs; S32 NOT COMPLETED | [Balanced sensitivity record](implementation_logs/BDA-STEP-14_BALANCED_MINING_SENSITIVITY.md) |
| BDA-STEP-15 | VERIFIED for final report, comparison tables, figures and revalidation of STEP-11–14 manifests; author-exact reproduction BLOCKED | [Final reproduction record](implementation_logs/BDA-STEP-15_FINAL_REPRODUCTION.md) |
| BDA-FINAL-CLOSEOUT | VERIFIED for final status reconciliation, source/artifact integrity, non-research checks and append-only DOCX update; no experiments or Git-history changes | [Final closeout record](implementation_logs/BDA-FINAL-CLOSEOUT.md) |

The paragraph below is retained as a historical STEP-12 checkpoint; it was superseded by the later entries above: Last completed operational step: BDA-STEP-12 / S26–S28, VERIFIED for its bounded audit, sampler diagnostic and complete independent baseline mining. Synthetic rows remain DIAGNOSTIC_ONLY and were not mined. Exact paper reproduction remains BLOCKED by source-snapshot, grouping, event/severity, 132-feature-vocabulary and other author-method uncertainties. Pruning and the full threshold grid remain pending STEP-13; the Spark stability-aware extension has not started.

**Historical STEP-15 checkpoint:** BDA-STEP-15 was complete for reporting; the unresampled grid was 240/240 and the STEP-14 ROS grid 480/480 complete. Those are independent reconstructions; author-exact reproduction was not achieved. S32 and the Spark extension had not started at that checkpoint.

## Historical repository snapshot recorded during STEP-03

Historical STEP-03 findings, with branch/HEAD/status inspected again in STEP-06:

- Root: /home/humaira/projects/bda_stability_aware_arm, existing Ubuntu WSL2 project.
- Branch: master.
- HEAD: 9c747e6ebeb49abfc363c37dab8002ef761d1e5e.
- origin: https://github.com/humairazaman/bda-stability-aware-arm.git.
- Git initialization and tracked .gitignore already exist; their old pending entries were stale.
- At STEP-03 start, git status showed only untracked AGENTS.md; tracked files were otherwise clean.
- STEP-03 changes only this tracker and the two approved retrospective implementation logs.
- No research scripts are present in the inspected project inventory; results/ was empty at reconciliation.
- Live remote HEAD/master remains unverified: STEP-01 queries failed due to DNS and then unavailable HTTPS credentials. A cached origin/master match is not proof of current server state.
- No commit, push, branch switch, or remote change was performed in these operational steps.

## Current repository state at BDA-STEP-15

- Branch: `master`; HEAD: `d61fabada4ff317eb76b9ece2530fa25fbc842f5`.
- The worktree contained pre-existing changes through STEP-14 before STEP-15 began. STEP-15 preserved them and added the report generator, tests, final report artifacts, and documentation listed in the STEP-15 log.
- `origin/master` appeared as the local tracking reference in `git status`; no fetch was performed, so this does not establish the live GitHub state.
- No commit, push, branch switch, or remote edit was performed.

## Environment setup and inventory

| Setting | Recorded value | Evidence classification |
|---|---|---|
| Host | Windows 11 | Historical setup report |
| Guest | WSL2 Ubuntu 24.04.2 LTS | Independently inspected in STEP-01 |
| Processor | Intel Core i5-1235U | Independently inspected in STEP-01 |
| Physical RAM | 7.73 GB | Historical setup report |
| WSL memory / processors | About 5.8 GiB / 4 | Independently inspected in STEP-01 |
| Python | 3.12.3 | Independently inspected in STEP-01 |
| Java | OpenJDK 17.0.21.0.3 | Independently inspected in STEP-01 |
| PySpark | 4.3.0 | Installed-package metadata checked in STEP-01 |
| NumPy | 2.2.6 | Installed-package metadata checked in STEP-01 |
| Py4J | 0.10.9.9 | Installed-package metadata checked in STEP-01 |
| Virtual environment | .venv | Existing project environment |
| Spark settings | local[2], driver 2g, shuffle partitions 4 | Recorded configuration; initial laptop limits |

Configuration: configs/environment.yaml. Dependency snapshot: requirements.lock.

Initial requirements.lock SHA-256, computed in STEP-01 and confirmed in STEP-03:
`599f283d0a0d1dfe250faba45e74138acce036fb9f92761dd6c1f66cab3b122f`.

The original lock pinned numpy, py4j, and pyspark only. BDA-STEP-12 added exact approved pins for imbalanced-learn 0.14.0, scikit-learn 1.6.1, scipy 1.15.2, mlxtend 0.23.4, pandas 2.2.3, matplotlib 3.10.1 and their resolved transitive dependencies; the complete current set is in requirements.lock. The existing .venv was updated only after compatibility review and approval; `pip check` passed. PyArrow was not installed because Spark's non-Arrow fallback successfully read the small per-province view.

STEP-01 disk readings were approximately 950 GB available on / and 31 GB on /mnt/c. They are historical readings; host free space and virtual disk capacity must be assessed before large runs.

## Historical setup checks — reported, not rerun

The 11 November 2026 setup entry reports:

- Windows hardware/WSL verification; Ubuntu/Python/Java checks; Java installation; .venv creation; VS Code WSL connection; PySpark installation.
- Successful Hello PySpark and DataFrame tests.
- Successful Parquet write/read round trip.
- Successful FP-Growth frequent-itemset and association-rule tests.
- Successful Python dependency check (pip check).
- Six CSVs copied and byte-compared.
- Temporary smoke-test scripts removed and initial requirements.lock created.

These smoke tests used artificial sample data. Neither STEP-01 nor STEP-03 reran them. Retained historical statements and config flags are not independent research validation or a retained machine-readable test report.

## Dataset inventory and pending validation

Source reported: Thailand TRAMS Road Accident Data.
Directory: data/raw/trams_2019_2024/.
Six annual filenames/sizes verified in STEP-01 and confirmed in STEP-03:

| Year label | Filename | Bytes |
|---|---|---:|
| 2019 | accident2019.csv | 9186050 |
| 2020 | accident2020.csv | 11039682 |
| 2021 | accident2021.csv | 10379365 |
| 2022 | accident2022.csv | 10567379 |
| 2023 | accident2023.csv | 12093622 |
| 2024 | accident2024.csv | 11260816 |

Filename years, strict UTF-8 BOM encoding, schema, malformed-record behavior, logical record counts, and missing/empty-field counts were profiled in BDA-STEP-09. These are filename-year profiles, not verified occurrence-date coverage. No claim of matching the paper's national total is made.

BDA-STEP-08 created `artifacts/manifests/raw_sources.json` with the six current SHA-256 values. Source URLs/acquisition dates remain UNKNOWN, and historical author-snapshot identity is unestablished. The manifest records current bytes; it does not prove the paper used these exact bytes. Do not redownload or alter existing files merely because an old planning tracker lists acquisition as pending.

STEP-03 checked raw filenames, sizes, and modification times before/after documentation changes. It did not parse, hash, or modify CSV content; metadata checks do not establish historical byte identity.

## Guide context and Master Guide step mapping

Reference directory:
`/mnt/c/Users/PMLS/Desktop/MS/3rd-Semester/big data/Project/project-guide`.

Original paper:
`1.Association Rule Mining of Road Traffic Accidents in Thailand.pdf`.

Master guide Markdown and DOCX both state Version 1.0, prepared 11 November 2026. STEP-01 compared their extracted text, finding formatting-only differences. Markdown is the primary reading copy, with DOCX equivalent. INITIAL_SETUP_CHECKLIST.md and PROJECT_PROGRESS_TRACKER.md retain historical planning statements; they are not the current repository tracker. References remain unchanged.

| Master Guide steps | Evidence-backed position |
|---|---|
| S01 | VERIFIED for specification/evidence coverage after STEP-05: all tables/figures/equations inspected; U01–U19 remain OPEN; no empirical reproduction claim |
| S02 | COMPLETE / VERIFIED for bounded evidence investigation/classification in STEP-06; missing author settings remain unresolved, not default-resolved |
| S03–S08 | Substantial setup completed/reported; STEP-01 checked Linux runtime/hardware subset; Windows/editor evidence remains historical |
| S09–S11 | Initial pinned Spark stack/configuration exists; lock hash now recorded; smoke tests remain historical reports |
| S12 | Git and .gitignore verified; full planned documentation/package structure not yet established |
| S13 | Six files present; full acquisition/provenance requirements incomplete |
| S14 | VERIFIED for current-byte SHA-256 manifest (STEP-08); historical author snapshot remains unknown |
| S15 | VERIFIED for strict CSV encoding, record counts and observed schema profile (STEP-09) |
| S16–S25 | VERIFIED within bounded implementation scopes: canonical preservation, province/category/severity processing, independent encoding and validated transaction views; exact paper equivalence remains blocked |
| S26–S28 | VERIFIED for independent diagnostic/baseline scope in STEP-12; SMOTE output invalid for categorical mining; baseline Apriori/CAR complete |
| S29–S31 | Pruning, full threshold-grid and published-rule numerical comparison pending STEP-13; no author-exact reproduction claim |
| S32–S44 | Completed within the documented bounded extension scope: related-work review, regional Spark FP-Growth, stability-aware selection, locked holdout evaluation, sensitivities, temporal validations and final handoff; see extension progress and final closeout |

S01 specification, V01 local visual inspection and S02 classification are complete within their stated scopes. BDA-STEP-07 froze the preparation protocol. BDA-STEP-08 completed S14 current-byte provenance, and BDA-STEP-09 completed S15 profiling. The guide nominally lists S03 after S02; existing setup evidence was reconciled instead of reinstalling it.

## Unresolved methodology and implementation requirements

- Confirm paper/source snapshot equivalence and actual record/year coverage.
- Resolve nine-versus-ten retained fields and missing complete category groupings.
- Establish incident/person severity semantics, time boundaries, NULL/other policy, and multi-vehicle/multi-cause treatment.
- Resolve 132-column interpretation and SMOTE-generated fractional one-hot handling before association mining.
- Establish sampling settings, Apriori implementation/limits, strict/inclusive thresholds, consequent policy, lift filtering, pruning/ties, and figure data.
- Preserve the distinction between Python paper reproduction and the proposed Spark extension; Spark was not attributed to the original paper.
- Before extension experiments: verify novelty, freeze the stability statistic, discovery-only candidate policy, shared rule budgets, and held-out-region protocol.
- Confirm live remote refs when access is available; review any dependency additions separately.

## S01 / V01 findings retained after S02

Artifacts: [PAPER_ANALYSIS.md](PAPER_ANALYSIS.md), [DECISION_LOG.md](DECISION_LOG.md), and [STEP-04 record](implementation_logs/BDA-STEP-04_PAPER_REQUIREMENT_MATRIX.md).

Coverage: twenty components; all Tables I–VII, Figures 1–4 and equations accounted for; 30 example rules; [P]/[D]/[U] distinctions; U01–U18 retained and U19 added for the support-equation ambiguity. V01 is VERIFIED after actual local rendering through existing Windows.Data.Pdf; all nine pages were viewed. Earlier publisher-only access limits are historical. Publisher/local byte identity is not asserted because observations now refer directly to the fingerprinted local source.

New target discrepancies:

- Results Bangkok MAJOR pruned count is 341, while Conclusion says 342.
- Summing the nine Results-based pruned cells gives 12531, or 12532 with the Conclusion variant. The guide's 12030 aggregate is inconsistent with its own cells.
- Some published example metrics/prose conflict under a common-population interpretation. They are preserved, not repaired.
- Paper selected provincial total 24037 is a Table I arithmetic sum, not a verified local CSV total.

These findings qualify earlier historical guide-derived summaries. All table values match the visually inspected local PDF. Figure 4 now has all sixteen point-label values in PAPER_ANALYSIS.md section9; Figures 2/3 have unlabeled bars, so exact counts remain unavailable. Equation (2) denominator is antecedent support; equation (3) denominator is the product of supports. Equation (1) literally uses record-set union, differing from the guide joint-occurrence interpretation (U19).

Historical STEP-05 recommendation was S02 investigation; STEP-06 now completes it. STEP-05 did not search author supplements. STEP-06 did search official metadata, publisher/author pages and library documentation, without recovering a complete author protocol. Neither step contacted authors, created raw manifests, parsed CSVs, implemented algorithms or ran experiments. U19 now has an explicitly proposed joint-occurrence interpretation, not a recovered author-code resolution.

At the STEP-15 snapshot, current-file source fingerprinting (S14), strict profiling (S15), canonical preservation (S16), and bounded independent preprocessing (S17–S25) were complete for the original six files, while extension experiments had not started. Later extension/temporal work is recorded in the final closeout; original-paper SMOTE-Tomek's invalid categorical outputs remain diagnostic-only.

## BDA-STEP-03 reconciliation record

- Date / phase: 16 November 2026 / operational documentation.
- Objective: preserve STEP-01/02 evidence and correct stale progress statements.
- Inputs: accessible conversation reports/tool outputs, current AGENTS.md, this tracker, environment config, lock, ignore rules, Git state, project/reference inventory, and relevant guide sections.
- Actions: read context; inspect branch/HEAD/status and file inventory; confirm lock hash; record raw metadata; create two retrospective logs; reconcile this tracker.
- Files created: implementation_logs/BDA-STEP-01_REPOSITORY_AUDIT.md and implementation_logs/BDA-STEP-02_AGENTS_CONFIGURATION.md.
- File modified: docs/PROGRESS.md.
- Findings / issue cause: planning snapshots and the local setup tracker had not been updated after Git/setup work; historical test claims lacked retained execution artifacts.
- Resolution: classify evidence explicitly and replace stale pending setup statements with bounded verified/reported statuses.
- Validation: complete documentation re-read, evidence/consistency review, protected-file hash comparison, raw metadata comparison, Git status and diff review. Final observed results are recorded in the STEP-03 conversation.
- Remaining issues: scientific/provenance/remote questions listed above.
- Final status: documentation reconciled; final validation evidence accompanies this step in conversation.
- Next recommended step: S01 after approval.


## Historical S02 investigation and readiness handoff

Evidence and current states: [DECISION_LOG.md](DECISION_LOG.md#step-06--s02--evidence-investigation-and-current-classification). Gates: [PAPER_ANALYSIS.md section10](PAPER_ANALYSIS.md#10-step-06--s02--implementation-gates-and-controlled-reconstruction). Actual work: [STEP-06 record](implementation_logs/BDA-STEP-06_METHODOLOGY_BLOCKERS.md).

- BLOCKED_PENDING_EVIDENCE: U01, U03, U08, U09 (four). Author-exact source snapshot, grouping maps,132-column vocabulary and synthetic categorical handling were not recovered.
- RECONSTRUCTION_DECISION_PROPOSED: U02, U04, U05, U06, U07, U10, U11, U12, U13, U14, U15, U19 (twelve). R proposals distinguish engineering choices from paper facts; approval would not make missing author settings historically verified.
- NONBLOCKING_OPEN: U16, U17, U18 (three). These still constrain specific figure/target claims; they do not block independent source auditing.
- EVIDENCE_RESOLVED: zero whole issues. Official metadata resolves subfacts and library documentation explains current behavior, but no plausible default resolves a missing original setting.

Official MOT metadata supports event-record scope and distinct event/report dates, first-vehicle and casualty-count fields. Local schema equality is untested. Current source timestamps do not prove original snapshot identity. The bounded public supplement search found no authenticated code/maps/settings; this is not proof of nonexistence. No author email was sent; targeted questions are drafted in the decision log.

READY NOW (evidence readiness, execution still needs approval): source inventory and SHA-256 provenance, followed by read-only schema/row/category profiling after manifest validation. Late-stage issues do not obstruct these.

READY WITH CONTROLLED ASSUMPTIONS: canonical schema/severity, reviewed independent mappings and vocabulary, valid unresampled Apriori/CAR/pruning and a bounded sampler diagnostic, each only after its preceding gates and explicit protocol freeze. Preserve exact vs independent-reconstruction claims and actual data/filter lineage.

BLOCKED: exact author snapshot/maps/132 claims without evidence; mining fractional or factor-invalid synthetic records; presenting alternative categorical sampling as original SMOTE; claiming simultaneous exact matches to contradictory rule metrics or a single uncontested aggregate.

Equation (1)'s literal record-set OR is preserved as a conflict. R19 proposes joint support n_joint/N, confidence n_joint/n_A and lift n_joint*N/(n_A*n_B), backed by a mathematical counterexample showing OR may yield confidence>1. Authors' actual code remains unknown. All numerical targets and341/342 variants remain unchanged.

Historical STEP-06 next action was BDA-STEP-07 protocol freeze; this is now complete. Final F01–F10 decisions select/clarify the earlier R proposals and V1–V10 define sensitivity requirements. That was the final planned preparation task and is now complete; no additional general methodology planning cycle is proposed. Later data-dependent validations are implementation gates. No original-paper reproduction or stability-aware extension experiments have started.

STEP-06 completion validation: all19 issue IDs and single-state assignments checked; documentation re-read; protected-file/raw-metadata comparison and `git diff --check` outcomes recorded in the STEP-06 log. No commit/push, branch change, package installation, raw modification or research code creation was performed. STEP-06 handed over to STEP-07; see the current implementation checkpoint below.


## Final implementation freeze (historical snapshot)

Protocol: [IMPLEMENTATION_PROTOCOL.md](IMPLEMENTATION_PROTOCOL.md), ID `paper-reconstruction-v1`. Decision history: [STEP-07 final decisions](DECISION_LOG.md#step-07--final-independent-protocol-decisions). Operational evidence: [STEP-07 log](implementation_logs/BDA-STEP-07_IMPLEMENTATION_FREEZE.md).

Final preparation is complete. Frozen independent choices cover source identity, eight predictors/separate severity, lossless fallback categories where author groupings are unavailable, explicit time/missing/severity handling, shared transaction views, sampler diagnostic/gates, Apriori thresholds, CAR family, joint metrics, lift and deterministic pruning. These settings are not author-reported defaults. U01–U19 retain their evidence states and historical discrepancies; none is marked wholly evidence-resolved.

The original paper path remains separate from the Spark extension. Shared ingestion/preprocessing is implemented once. New files are created only in their authorized ticket, following the Master Guide architecture. S22–S25 are not claimed computationally complete: STEP-15 will materialize/test their concrete configs, targets and artifact IDs under this frozen contract.

The completed coding tickets are **BDA-STEP-08 / S13–S14** (source inventory and manifest), **BDA-STEP-09 / S15** (strict CSV profile), and **BDA-STEP-10 / S16** (source-preserving canonical schema and event audit). S16 does not resolve historical dataset snapshot equivalence or the 2023 duplicate `ACC_CODE` interpretation.

Ordered subsequent tickets: STEP-10 canonical schema; STEP-11 provincial/Table I audit; STEP-12 mappings; STEP-13 categorical/severity validation; STEP-14 vocabulary/representations; STEP-15 metrics/targets/config/input validation; STEP-16 SMOTE-Tomek diagnostic; STEP-17 Apriori; STEP-18 CARs; STEP-19 pruning; STEP-20 sequential grid/numerical assessment. Inputs, files, outputs, tests, documentation and blockers are defined per ticket in protocol section9. This backlog is not blanket execution authorization.

Later gates remain: observed schema/calendar/identity before canonical release; explicit reviewed mapping and factor semantics before transactions; package/runtime approval and small diagnostic before provincial sampling; exact binary AND categorical validity before balanced mining; validated complete itemsets/metrics before CAR/pruning; pilot/resource/full-run approval before48-cell analysis. If U09 fails, report diagnostic-only balanced results and a blocked branch; an unresampled independent comparator needs separate execution approval, not a new general planning cycle. Exact author snapshot/maps/132 claims and inconsistent target certification remain blocked.

Package candidates were reviewed online against primary release metadata/source; requirements.lock/configs/environment.yaml were not changed. Preserve Python3.12.3, Java17.0.21.0.3, PySpark4.3.0, NumPy2.2.6 and Py4J0.10.9.9. Candidate additions are runtime-unverified and require a constrained transitive lock review and approval at actual need; STEP-08/09 require no new packages.

At the time of the STEP-07 freeze, no implementation had started; later authorized coding tickets are recorded below. The protocol freeze is VERIFIED as documentation, not empirical reproduction. No further general planning round is proposed.


## BDA-STEP-08 source provenance

The generated, git-ignored [raw source manifest](../artifacts/manifests/raw_sources.json) fingerprints six expected annual CSVs. Deterministic source ID: `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`. SHA-256 values and byte sizes are in the [STEP-08 log](implementation_logs/BDA-STEP-08_SOURCE_PROVENANCE.md). URL and acquisition date fields remain `UNKNOWN`.

Implementation: `src/bda_arm/shared/artifacts.py` streams files in 1 MiB chunks, validates exact directory contents/year mapping, detects source changes during/re-after hashing, validates the JSON contract and refuses a conflicting manifest overwrite. Six standard-library unittest cases passed. Repeated manifest generation produced the same source ID; independent `sha256sum` and manifest re-verification matched. CSV contents were not parsed or changed in S14; no packages were installed. Manifest remains excluded by `.gitignore`.

S13 expected-file inventory and S14 current-byte manifest are VERIFIED within scope. Historical source snapshot equivalence and occurrence-year coverage remain unknown. S15 is VERIFIED for the observed encoding, logical records, missingness and exact header comparison; detailed evidence is in the STEP-09 log and versioned profile outputs. At that checkpoint the recommended next ticket was BDA-STEP-10 / S16, now completed below.

## BDA-STEP-09 / S15 CSV profiling

The reusable strict streaming profiler is `src/bda_arm/shared/dataset_profile.py`; ten synthetic unit cases cover CSV parser edge cases. For source ID `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`, all six files strictly decoded as UTF-8 with BOM, used comma delimiters, and parsed without malformed-width rows or multiline quoted data records. Total logical data records: **149,906**, which is **20,873 above** the paper's 129,033 target; observed columns are 19 (2019) and 38 (2020–2024). Thirteen exact names are common to all years. This does not prove paper snapshot/population equivalence. See [DATA_DICTIONARY.md](DATA_DICTIONARY.md), [STEP-09 log](implementation_logs/BDA-STEP-09_CSV_PROFILING.md), and ignored outputs under `../results/dataset_profile/<source_id>/` for per-column counts and full schema details.

No canonicalization, normalization, province filtering, source modification, package installation, or experiment was performed during S15. The larger 2019 empty-field count and year-to-year field differences were retained for S16 review. S16 later established only source-preserving mappings; date/type parsing, missing-token semantics, event identity, category grouping and severity remain unresolved.

## BDA-STEP-10 / S16 canonical schema and event identity

**Status: VERIFIED for source-preserving canonicalization, row accounting, Parquet read-back, source fingerprints, and the bounded event-ID audit. Event identity itself remains unresolved.** Implementation and evidence: [S16 log](implementation_logs/BDA-STEP-10_CANONICAL_INGESTION.md), [versioned schema](../configs/data_schema.yaml), and [updated data dictionary](DATA_DICTIONARY.md).

Schema `trams-canonical-preserve-v1` maps only evidenced source fields and retains every original parsed header/value pair. All values remain text; no category grouping, date/numeric parsing, province filtering, severity coding, sampling, or deduplication occurred. A deterministic source-row provenance ID is added and is not represented as an event ID. The 2019 `รถคันที่ 1` versus 2020–2024 `รถคันที่1` vehicle-field mapping remains unresolved; the 2019 value is retained only in raw fields. The 2019 schema difference (19 columns; serious/minor injury and `ACC_CODE` absent) is preserved rather than coerced to the later 38-column source schema.

| Year | Source columns | Rows read | Canonical rows | Rejected | All-fields-empty rows retained |
|---:|---:|---:|---:|---:|---:|
| 2019 | 19 | 40,246 | 40,246 | 0 | 21,052 |
| 2020 | 38 | 21,239 | 21,239 | 0 | 0 |
| 2021 | 38 | 20,062 | 20,062 | 0 | 0 |
| 2022 | 38 | 20,566 | 20,566 | 0 | 0 |
| 2023 | 38 | 23,841 | 23,841 | 0 | 0 |
| 2024 | 38 | 23,952 | 23,952 | 0 | 0 |
| **Total** | — | **149,906** | **149,906** | **0** | **21,052** |

All 21,052 all-empty 2019 rows remain in the output with a structural quality flag. `ACC_CODE` is absent in 2019; IDs are nonempty and unique in 2020–2022 and 2024. In 2023, 23,841 rows have 22,139 distinct IDs: 1,641 repeated-ID groups and 1,702 excess rows; all groups contain distinct raw records. No cross-year repeated ID was observed. Neither ID repeats nor matching feature signatures authorize deduplication. Source identity is still limited to the current six-file manifest; the author dataset snapshot remains unverified.

The canonical total is 20,873 above the paper's reported 129,033 national source records. No rows were removed to approach that figure; no equivalence to the paper's historical snapshot or population is claimed. This figure is not comparable to the paper's 24,037 selected provincial records.

Artifact: `data/canonical/source-c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45__trams-canonical-preserve-v1-0dab0e1479f9-53fdad77/` (git-ignored). Manifest records Parquet part hashes, source/schema/code fingerprints, row counts, and runtime metadata. The PySpark Parquet read-back matched all six yearly counts and total. Existing Python test discovery: 27 tests passed; `git diff --check` passed. No dependency installation, commit, push, branch change, or raw CSV modification occurred.

At the S16 checkpoint, the next recommended ticket was BDA-STEP-11 / S17 provincial subset and Table I audit. That ticket is now completed below; its evidence preserves the 2019 empty rows and 2023 duplicate-ID groups without deduplication.

## BDA-STEP-11 / S17–S25 paper preprocessing

**Status: VERIFIED for bounded implementation and structural validation; PAPER_METHOD_EQUIVALENCE_BLOCKED.** The run consumed the final S16 Parquet artifact and reverified all six raw-file hashes. Exact province selection retained 23,862 records across Bangkok (11,618), Chonburi (6,808), and Nakhon Ratchasima (5,436). Local source records are not the same unit as the paper's Table I individuals; no direct total-count reproduction claim is made. The paper reports 24,037 individuals across the three provinces.

Independent complete-count priority classification labeled 20,632 selected records; 3,230 selected 2019 records remain unclassified because serious/minor count fields are absent, not imputed as zero. The categorical view retains every selected source record. There are 185 predictor category dimensions under exact identity fallbacks and limited evidence-supported direct mappings, compared with the paper's reported 132 encoded attributes; this difference is diagnostic, not a tuning target. The one-hot view has a separate class column, 0/1 features, and exact parity with item arrays for its 10,656 explicitly eligible records. Eligibility is an independent engineering decision, not a recovered author rule.

All 21,052 fully empty 2019 source records remain in the raw CSV and canonical S16 artifact. They have no exact province label and therefore do not enter the three-province view; there was no additional content-based deletion. For 2023, the S16 full-file audit found 1,641 repeated `ACC_CODE` groups / 1,702 excess rows, all with distinct raw records. The S17 selected provinces contain 294 such groups / 318 excess rows. No row was deduplicated; event identity remains unresolved.

The local Table I person-count aggregation is incomplete for MAJOR/MINOR because 2019 injury subtypes are absent. Output separates observed people counts and coverage and marks comparisons partial/non-comparable. Local provincial source-record totals are not arithmetically compared to the paper's 24,037 individual count.

## BDA-STEP-12 / S26–S28 — SMOTE diagnostic, Apriori and CARs

**Status: VERIFIED for the scoped audit, diagnostic and independent baseline mining; synthetic categorical mining BLOCKED; author-exact reproduction BLOCKED.** Final versioned run `...__af4da722bc4d` revalidated all STEP-11 input fingerprints and the six raw SHA-256 values. Of 23,862 selected source records, 10,656 met the frozen independent mining eligibility gate; the 13,206 noneligible rows were accounted for by exclusive first-applicable reasons (9,357 invalid month parse, 619 missing vehicle, 3,230 pre-2020).

Per-province SMOTE-Tomek was executed with the frozen independent settings. Every resampled matrix had fractional values and factor-cardinality violations, so all three outputs remain `DIAGNOSTIC_ONLY` and were excluded from mining. The explicitly permitted unresampled source-record baseline completed full Apriori (`min_support=0.01`, `max_len=None`) and both compound-RHS and severity-only CAR families: 6,715 / 7,281 / 6,312 itemsets for Bangkok / Chonburi / Nakhon Ratchasima. Rules were generated at inclusive confidence 0.4; strict lift>1 counts are retained separately. No pruning or threshold-grid experiment ran.

The Table III comparison figure and all run outputs are size/SHA-256 indexed by the run manifest. The local source-record class totals differ substantially from the paper table and are not asserted to share units, event scope, or historical snapshot. Exact source/mapping/severity/132-attribute and author sampling/rule-method blockers remain open. All 54 repository tests passed; source/input/output fingerprint checks, metric fixtures, and `git diff --check` passed. See the [STEP-12 record](implementation_logs/BDA-STEP-12_SMOTE_APRIORI_CARS.md) for per-province counts, resource use, hashes, and artifacts.

Next authorized module recommendation: **BDA-STEP-13 — pruning, threshold-grid experiments, and published-results comparison**. Treat current rule outputs as an independent unresampled baseline and preserve the synthetic-data gate.

## BDA-STEP-13 / S29–S31 rule pruning and threshold experiments

**Status: VERIFIED for the independent unresampled baseline pruning policy, complete threshold grid, predeclared sensitivities, output comparisons, and indexed artifacts. AUTHOR-EXACT REPRODUCTION REMAINS BLOCKED.** Final run ID: `paper-grid-af4da722bc4d-7fae795de76c`; manifest: `artifacts/manifests/paper_grid_paper-grid-af4da722bc4d-7fae795de76c.json`. All 240 planned cells completed (48 core cells and 192 V6/V7/V8/V9 sensitivity cells); no grid cell was incomplete. The balanced SMOTE-Tomek branch remains excluded because every STEP-12 province output failed categorical validity.

The frozen independent F09 policy removes a rule only when another rule has the same antecedent, a strict consequent superset, and confidence and lift no lower; comparisons use exact integer cross-products and a fixed candidate set. Stable ordering and a per-rule witness trace handle ties deterministically. At support 0.01/confidence 0.4, raw / lift-qualified / pruned counts by FATAL, MAJOR, MINOR were Bangkok `0/0/0, 0/0/0, 21,100/17,543/12,604`; Chonburi `0/0/0, 0/0/0, 20,551/17,142/11,207`; Nakhon Ratchasima `11/11/9, 0/0/0, 16,107/13,762/9,545`. These are independent local source-event rules, not the paper's balanced-population rule counts.

The local aggregate at that operating point is 57,769 raw, 48,458 after lift, and 33,365 after pruning. Published Results cells sum to 12,531; replacing the Bangkok MAJOR Results value 341 with the Conclusion value 342 gives 12,532; Master Guide 12,030 remains unsupported. None is silently selected as authoritative. Chonburi FATAL has zero locally generated rules at every threshold in this unresampled baseline, so Table IV's candidate counts and Figure 4's 16 published counts are not reproduced here. All 30 example rules from Tables V–VII remain `NOT_COMPARABLE_NO_AUTHOR_TOKEN_CROSSWALK`; no category code semantics were invented. These gaps are compatible with different populations and unresolved method decisions and are not proof of a specific cause.

The final manifest indexes six source hashes and 118 outputs, including all 96 retained-rule/trace files. Source hashes and output sizes/hashes matched; exact count-derived support/confidence/lift were checked for 231,025 retained rules across 48 mainline cells. The full repository suite passed (65 tests). Peak Python RSS was 117.95 MiB (Bangkok), 114.07 MiB (Chonburi), and 94.60 MiB (Nakhon Ratchasima); sequential province run times were 62.15 s, 70.34 s, and 35.52 s. No Spark process or dependency installation was used. Earlier failed/superseded pilot runs and corrections are itemized in the [STEP-13 log](implementation_logs/BDA-STEP-13_RULE_PRUNING_GRID.md); their outputs are not the final run.

The S01–S31 issue cross-reference is appended to [DECISION_LOG.md](DECISION_LOG.md#bda-step-13-issue-resolution-cross-reference). No U01–U19 author-methodology state is resolved by numerical comparison. Existing logs are available for BDA-STEP-01, -02, and -04 through -12; BDA-STEP-03 has no standalone log and remains represented by the retrospective progress record. Historical command/output details absent from those records are explicitly `UNKNOWN`, not reconstructed as facts. The extension remains separate and has not been run. S32 is the next Master Guide section only if separately authorized; it requires a related-work review that was not performed in this ticket. The task-sequence label BDA-STEP-14 / S32 conflicts with the older BDA ticket mapping in `IMPLEMENTATION_PROTOCOL.md` (where BDA-STEP-14 is S20/S21). Reconcile the operational label before opening another step record. Exact author reproduction blockers do not invalidate the completed local baseline analysis, but prevent author-exact claims.

Validation: the complete suite reported 65 passed; all 240 statuses are COMPLETE; six source fingerprints and 118 output hashes matched; all 48 primary pruning CSV/trace pairs and 231,025 retained-rule metric tuples passed; `git diff --check` passed. No raw data, earlier STEP-11/12 artifacts, Git history, branch, or remote was modified. No commit or push was made.

Versioned outputs, file fingerprints, validation summaries, category profiles, class balance and two descriptive SVGs are indexed by `artifacts/manifests/paper_input_source-...79e4fe83.json`; see the [S17–S25 implementation record](implementation_logs/BDA-STEP-11_PAPER_PREPROCESSING.md). Python standard-library helpers and PySpark local[2] transformations were used; no packages were installed. Runtime: 201.564 seconds; Spark Java RSS at end: 2,635.7 MiB; WSL available memory: 3.657 GiB before and 1.092 GiB after. Spark caching was disabled. Avoid concurrent resource-intensive jobs.

An earlier generated report version `...2e3ca7fa` contained an arithmetic field that compared source records with individuals; it is retained as an immutable earlier artifact. The final version `...79e4fe83` replaces that with `NOT_COMPARABLE_DIFFERENT_UNITS`; its manifest binds the corrected implementation hash. All 45 repository unit tests, source-hash verification, transaction parity checks, and `git diff --check` passed.

At the STEP-11 checkpoint, remaining blockers included author location/collision group maps (U03), source snapshot identity (U01), event/severity unit semantics (U04), complete 2019 predictor availability, author 132-column vocabulary/missing-category behavior (U06/U08), and synthetic categorical validity (U09); at that point no S26–S28 experiment had run and STEP-12 was the requested next module. The results of that module are recorded below and in its dedicated log.


## BDA-STEP-14 — Balanced mining sensitivity and parser recovery audit

**Status: VERIFIED for diagnostic validity findings, two independent RandomOverSampler sensitivities, all 480 threshold-grid cells, numerical comparisons, and output fingerprinting. AUTHOR-EXACT SMOTE-TOMEK REPRODUCTION REMAINS BLOCKED.** Full evidence and limitations: [STEP-14 implementation log](implementation_logs/BDA-STEP-14_BALANCED_MINING_SENSITIVITY.md). Final run `balanced-sensitivity-c68682b184b2bc92-2b9cf960b11b`; its ignored manifest indexes 271 generated files.

- Reinspection of STEP-12 outputs confirms the SMOTE-Tomek matrices contain 17,935–44,167 fractional one-hot cells per province and invalid multi-active collision/location/weather factors. Severity remained separate. These outputs remain diagnostic-only; they were not rounded, repaired, or mined. No SMOTENC experiment ran.
- A strict read-only audit found all 9,357 frozen invalid-month exclusions are uniquely valid M/D/YYYY records where D/M/YYYY is impossible. The separate `UNAMBIGUOUS_MDY_RECOVERY` branch adds 8,928 records that pass all unchanged non-month gates; 429 still fail another frozen gate. Ambiguous slash dates (7,258) remain unchanged. The original baseline and its counts are untouched.
- RandomOverSampler (`auto`, seed 42) duplicates complete source rows. Across all six province/population matrices, binary values, factor cardinality, class labels, source lineage, and exact repeated-run determinism passed. Frozen baseline and date-recovery branches remain separate, independently labeled populations.
- The complete Apriori/CAR/F09 and five-variant grid completed **480/480 cells** (3 provinces × 2 populations × 80 cells). Published Table III/IV–VII and Figure 4 comparisons are numeric diagnostics only. ROS is not presented as the authors' SMOTE-Tomek method; author-equivalent units/settings remain unresolved.
- WSL available memory was checked before each province; jobs ran sequentially after available RAM recovered above the 3 GiB start gate. Python process peak RSS was about 265 MiB Nakhon, 335 MiB Bangkok, and 294 MiB Chonburi. No packages were installed; Spark handled versioned Parquet selection/audit, while Python performed sampling/mining/rules/figures.
- The current operational BDA-STEP-14 ticket covers this S26–S31 balanced sensitivity. It does not complete Master Guide S32, which remains NOT COMPLETED. The older planning-label mismatch is explicitly cross-referenced in the [decision log](DECISION_LOG.md#bda-step-14--balanced-sensitivity-evidence-and-operational-crosswalk); no Master Guide identifier was renumbered.

Generated outputs include `data/paper_balanced/<run_id>/`, `artifacts/paper/balanced_sensitivity/<run_id>/`, `results/paper_reproduction/balanced_sensitivity/<run_id>/`, four SVGs under `visualizations/paper_reproduction/balanced_sensitivity/<run_id>/`, and the hash-indexed manifest under `artifacts/manifests/`. Six raw SHA-256 hashes remain unchanged. The full test suite, final fingerprint audit, `git diff --check`, and final working-tree state are recorded in the BDA-STEP-14 handover.

Next recommended action: **BDA-STEP-15 — final reproduction report**, after approval. Preserve the valid unresampled baseline, ROS and parser-recovery sensitivities, diagnostic-only invalid SMOTE branch, paper-versus-local differences, and all unresolved U01–U19 limitations. This step does not authorize the Spark stability-aware extension.

## BDA-STEP-15 — Final paper reproduction report

**Status: VERIFIED for final evidence consolidation, current source/artifact fingerprint checks, comparison tables, figures and documentation. AUTHOR-EXACT REPRODUCTION REMAINS BLOCKED.** Full account: [BDA-STEP-15 log](implementation_logs/BDA-STEP-15_FINAL_REPRODUCTION.md); academic synthesis: [final report](PAPER_REPRODUCTION_FINAL_REPORT.md); issue-by-issue history: [findings register](REPRODUCTION_FINDINGS_REGISTER.md); run identities and hashes: [reproducibility summary](REPRODUCIBILITY_SUMMARY.md).

The final report uses source ID `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`, STEP-13 run `paper-grid-af4da722bc4d-7fae795de76c` and STEP-14 run `balanced-sensitivity-c68682b184b2bc92-2b9cf960b11b`. Source hashes were rechecked; the recorded outputs matched 30 STEP-11, 41 STEP-12, 118 STEP-13 and 271 STEP-14 manifest entries. The unresampled and ROS grids remain complete at 240/240 and 480/480. No expensive experiments were repeated.

The versioned report products are under `results/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/`; nine readable SVG/PNG pairs are under the corresponding `visualizations/paper_reproduction/final_report/` folder. V1/V2 draft output directories are retained but superseded and are not the final report. The full repository suite passed: **81 tests** with 14 Matplotlib/PyParsing deprecation warnings. `git diff --check` passed. U01–U19 remain open as author-evidence issues; Master Guide S32 and the Spark extension have not started.


## BDA-STEP-16 — Academic DOCX report

**Status: VERIFIED for editable DOCX package generation, content structure, source-hash preservation, and final v3 figure embedding. Visual page rendering remains unverified because no compatible renderer was available.**

Created `reports/BDA_Original_Paper_Reproduction_Complete_Report.docx` (729,366 bytes) and `docs/implementation_logs/BDA-STEP-16_ACADEMIC_DOCX_REPORT.md`. The report consolidates BDA-STEP-01–15 evidence, final v3 manifests/results, all U01–U19 issues, the BDA/Master Guide crosswalk, technology usage, and the recorded error/resolution chronology. It contains 20 numbered content sections, 15 tables, a Word-compatible TOC field, and all nine final v3 PNG figures.

The DOCX was reopened as a ZIP package; all XML/relationship parts parsed, table widths fit the configured text width, image relationships resolved, and embedded PNG payloads exactly matched the final v3 sources with valid CRCs. Six raw CSV SHA-256 values still match the existing source manifest. `git diff --check` passed. No package was installed and no raw data, experiment artifact, code, or prior figure was changed. The TOC may need updating in Word; pagination and visual table flow could not be checked without a DOCX renderer.

Author-exact reproduction remains blocked by U01–U19 and the recorded paper/guide discrepancies. Master Guide S32 and the Spark stability-aware extension remain not started.
