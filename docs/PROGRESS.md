# BDA Stability-Aware ARM — Progress Tracker

Last updated: 16 November 2026, BDA-STEP-09 / S15 (CSV source profiling).
Initial setup date: 11 November 2026.

## Current stage and evidence policy

Environment setup is reported complete, with runtime/package inventory independently checked in BDA-STEP-01. Repository setup and six source-file names/sizes are verified. No original-paper reproduction or stability-aware extension experiments have started. S01 has a twenty-component requirement matrix, published-target ledger and issue register. STEP-05 visually inspected the local PDF and verified V01; S01 is VERIFIED for the bounded methodology-specification task. STEP-06 completes S02 evidence investigation/classification; unknown author parameters remain explicitly unresolved, with controlled reconstruction proposals and stage-specific gates. STEP-07 now freezes explicitly labeled independent settings in IMPLEMENTATION_PROTOCOL.md; none has been implemented or executed. Author-evidence gaps remain unresolved.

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

Last completed operational step: BDA-STEP-09 / S15. V01 remains VERIFIED. The six manifest-verified source CSVs were parsed strictly and profiled; no scientific mining experiment has started. Next: BDA-STEP-10 / S16 canonical schema and event identity, requiring its own authorization.

| BDA-STEP-08 | VERIFIED for six-file inventory and current-byte SHA-256 manifest; historical source identity remains unknown | [Source provenance record](implementation_logs/BDA-STEP-08_SOURCE_PROVENANCE.md) |
| BDA-STEP-09 / S15 | VERIFIED for strict UTF-8/CSV parsing, six logical record counts, missingness counts and cross-year schema comparison; paper snapshot identity and field semantics remain unresolved | [CSV profiling record](implementation_logs/BDA-STEP-09_CSV_PROFILING.md) |

## Verified repository state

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

The lock currently pins numpy, py4j, and pyspark only; it is not a complete reproduction dependency environment. Any future dependency installation or upgrade requires a demonstrated need and approval.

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
| S16–S17 | Canonical event identity/schema and province/Table I reconciliation pending |
| S18–S31 | Shared preprocessing, valid transactions, paper protocol, SMOTE/Apriori/CAR/pruning and reproduction comparisons pending |
| S32–S44 | Novelty review, extension protocol/implementation, holdout evaluation, comparisons and final handoff pending |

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

Current-file source fingerprinting (S14) and strict profiling (S15) are complete for the existing six files. No original-paper rule-mining or stability-aware extension experiments have started.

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


## Final implementation freeze and current coding checkpoint

Protocol: [IMPLEMENTATION_PROTOCOL.md](IMPLEMENTATION_PROTOCOL.md), ID `paper-reconstruction-v1`. Decision history: [STEP-07 final decisions](DECISION_LOG.md#step-07--final-independent-protocol-decisions). Operational evidence: [STEP-07 log](implementation_logs/BDA-STEP-07_IMPLEMENTATION_FREEZE.md).

Final preparation is complete. Frozen independent choices cover source identity, eight predictors/separate severity, lossless fallback categories where author groupings are unavailable, explicit time/missing/severity handling, shared transaction views, sampler diagnostic/gates, Apriori thresholds, CAR family, joint metrics, lift and deterministic pruning. These settings are not author-reported defaults. U01–U19 retain their evidence states and historical discrepancies; none is marked wholly evidence-resolved.

The original paper path remains separate from the Spark extension. Shared ingestion/preprocessing is implemented once. New files are created only in their authorized ticket, following the Master Guide architecture. S22–S25 are not claimed computationally complete: STEP-15 will materialize/test their concrete configs, targets and artifact IDs under this frozen contract.

The completed coding tickets are **BDA-STEP-08 / S13–S14** (source inventory and manifest) and **BDA-STEP-09 / S15** (strict CSV profile). The next dependency-ready ticket is BDA-STEP-10 / S16 canonical schema and event identity, subject to separate authorization and review of the observed schema differences.

Ordered subsequent tickets: STEP-10 canonical schema; STEP-11 provincial/Table I audit; STEP-12 mappings; STEP-13 categorical/severity validation; STEP-14 vocabulary/representations; STEP-15 metrics/targets/config/input validation; STEP-16 SMOTE-Tomek diagnostic; STEP-17 Apriori; STEP-18 CARs; STEP-19 pruning; STEP-20 sequential grid/numerical assessment. Inputs, files, outputs, tests, documentation and blockers are defined per ticket in protocol section9. This backlog is not blanket execution authorization.

Later gates remain: observed schema/calendar/identity before canonical release; explicit reviewed mapping and factor semantics before transactions; package/runtime approval and small diagnostic before provincial sampling; exact binary AND categorical validity before balanced mining; validated complete itemsets/metrics before CAR/pruning; pilot/resource/full-run approval before48-cell analysis. If U09 fails, report diagnostic-only balanced results and a blocked branch; an unresampled independent comparator needs separate execution approval, not a new general planning cycle. Exact author snapshot/maps/132 claims and inconsistent target certification remain blocked.

Package candidates were reviewed online against primary release metadata/source; requirements.lock/configs/environment.yaml were not changed. Preserve Python3.12.3, Java17.0.21.0.3, PySpark4.3.0, NumPy2.2.6 and Py4J0.10.9.9. Candidate additions are runtime-unverified and require a constrained transitive lock review and approval at actual need; STEP-08/09 require no new packages.

No raw data or research code was modified, no package installed and no experiment/commit/push/branch mutation occurred. Protocol freeze is VERIFIED as documentation, not empirical reproduction. Validation evidence is in the STEP-07 log. Handover is ready for Luna; stop pending STEP-08 authorization. No further general planning round is proposed.


## BDA-STEP-08 source provenance

The generated, git-ignored [raw source manifest](../artifacts/manifests/raw_sources.json) fingerprints six expected annual CSVs. Deterministic source ID: `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`. SHA-256 values and byte sizes are in the [STEP-08 log](implementation_logs/BDA-STEP-08_SOURCE_PROVENANCE.md). URL and acquisition date fields remain `UNKNOWN`.

Implementation: `src/bda_arm/shared/artifacts.py` streams files in 1 MiB chunks, validates exact directory contents/year mapping, detects source changes during/re-after hashing, validates the JSON contract and refuses a conflicting manifest overwrite. Six standard-library unittest cases passed. Repeated manifest generation produced the same source ID; independent `sha256sum` and manifest re-verification matched. CSV contents were not parsed or changed; no packages were installed. Manifest remains excluded by `.gitignore`.

S13 expected-file inventory and S14 current-byte manifest are VERIFIED within scope. Historical source snapshot equivalence and occurrence-year coverage remain unknown. S15 is now VERIFIED for the observed encoding, logical records, missingness and exact header comparison; detailed evidence is in the STEP-09 log and versioned profile outputs. Next: BDA-STEP-10 / S16 canonical schema and event identity, after approval.

## BDA-STEP-09 / S15 CSV profiling

The reusable strict streaming profiler is `src/bda_arm/shared/dataset_profile.py`; ten synthetic unit cases cover CSV parser edge cases. For source ID `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`, all six files strictly decoded as UTF-8 with BOM, used comma delimiters, and parsed without malformed-width rows or multiline quoted data records. Total logical data records: **149,906**, which is **20,873 above** the paper's 129,033 target; observed columns are 19 (2019) and 38 (2020–2024). Thirteen exact names are common to all years. This does not prove paper snapshot/population equivalence. See [DATA_DICTIONARY.md](DATA_DICTIONARY.md), [STEP-09 log](implementation_logs/BDA-STEP-09_CSV_PROFILING.md), and ignored outputs under `../results/dataset_profile/<source_id>/` for per-column counts and full schema details.

No canonicalization, normalization, province filtering, source modification, package installation, or experiment was performed. The larger 2019 empty-field count and year-to-year field differences are retained for review. Source identity, types, dates, row units, missing-token semantics, event keys and severity remain unresolved. The approved next ticket is BDA-STEP-10 / S16; this update does not authorize it.
