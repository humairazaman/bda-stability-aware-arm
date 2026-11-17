# BDA-STEP-13 — S29–S31 Rule Pruning and Threshold Experiments

## 1. Step and status

- **Operational step:** BDA-STEP-13
- **Master Guide steps:** S29–S31
- **Date / phase:** 17 November 2026 / original-paper independent reconstruction
- **Final status:** **VERIFIED** for the frozen independent pruning policy, complete unresampled threshold grid, predeclared sensitivities, numerical comparison, and output fingerprinting. **AUTHOR-EXACT REPRODUCTION BLOCKED.**
- **Final run ID:** `paper-grid-af4da722bc4d-7fae795de76c`
- **Final run manifest:** `artifacts/manifests/paper_grid_paper-grid-af4da722bc4d-7fae795de76c.json`
- **Next:** BDA-STEP-14 / S32 can be considered only under separate authorization and its dependencies; no extension experiment was started here.

## 2. Objective and initial conditions

Implement and validate S29–S31 using already verified STEP-12 itemsets/CAR candidates. Do not repeat source preprocessing, SMOTE-Tomek, Apriori, or CAR generation. The locally mined results are from the valid unresampled independent-reconstruction baseline. STEP-12 SMOTE-Tomek outputs are `DIAGNOSTIC_ONLY` because their synthetic features failed categorical/factor validity; no balanced-branch rule output was consumed.

Before execution, the repository context was read as required: `AGENTS.md`, progress/protocol/decision/paper-analysis/technology records, STEP-12 log, Master Guide S29–S31, STEP-12 run configuration and manifests, STEP-11/12 artifacts, and the existing STEP-05 visual target ledger. The original PDF was not re-rendered: PDF inspection utilities are unavailable in this environment, and the already visually verified numerical ledger in `docs/PAPER_ANALYSIS.md` / the STEP-05 log was reused. No new visual claim is made.

At start, branch was `master`, HEAD was `d61fabada4ff317eb76b9ece2530fa25fbc842f5`, and the working tree already contained unrelated/uncommitted STEP-10–12 work. No existing changes were discarded. Source ID was `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`; STEP-12 run suffix was `af4da722bc4d`; STEP-11 artifact suffix was `79e4fe83`.

## 3. Inputs, protocol, and frozen pruning behavior

- Inputs: verified STEP-12 complete Apriori-derived compound-RHS and severity-only CAR candidates for Bangkok, Chonburi, and Nakhon Ratchasima; STEP-11 vocabulary; STEP-12 class denominators; raw-source manifest; `configs/paper_reproduction.yaml`; `experiments/paper_targets.yaml`; and the visual verification ledger.
- Protocol: `paper-reconstruction-v1`, with author facts separated from independent reconstruction choices.
- Mainline thresholds: support and confidence `>=` 0.01/0.02/0.03/0.04 and 0.4/0.5/0.6/0.7, evaluated from existing inclusive STEP-12 candidates using exact count comparisons.
- Mainline rule order: confidence filtering, then strict lift `>1`, then F09 pruning. Raw-before-lift, after-lift, and post-pruning counts are separately retained.
- F09 independent pruning: candidates with identical antecedent are compared; a strict consequent superset dominates only if confidence and lift are no lower. Comparisons use exact integer cross-products. Candidates are compared against a fixed complete input set; incomparable sides remain. Output ordering is confidence descending, lift descending, RHS size descending, then lexical LHS/RHS and rule ID. Every post-lift candidate has one trace entry with retained/removed status and a dominating witness where applicable.
- Sensitivity variants: V6 strict support/confidence; V7 severity-only RHS; V8 no lift filter; V9 strict-lift pruning. These ran at all 16 threshold combinations for each province.
- The 48-cell mainline grid plus 192 sensitivity cells gives 240 planned cells. Each province was run sequentially. No Spark job was launched.

## 4. Implementation and commands

Created `src/bda_arm/reproduction/pruning.py` and `src/bda_arm/reproduction/grid.py`; added `tests/test_pruning.py` and expanded `tests/test_grid.py`; updated `experiments/paper_targets.yaml`. The grid runner verifies source, STEP-11/12 artifact, vocabulary, protocol, configuration, paper-analysis and target hashes before calculating cells. It refuses an existing province output directory, uses no itemset/rule truncation, and indexes outputs in the run manifest.

Commands executed for targeted checks and final runs:

```text
PYTHONPATH=src .venv/bin/pytest -q tests/test_pruning.py tests/test_grid.py
PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step13-mplconfig .venv/bin/python -m bda_arm.reproduction.grid --province CHONBURI
PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step13-mplconfig .venv/bin/python -m bda_arm.reproduction.grid --province BANGKOK
PYTHONPATH=src MPLCONFIGDIR=/tmp/bda-step13-mplconfig .venv/bin/python -m bda_arm.reproduction.grid --province NAKHON_RATCHASIMA
PYTHONPATH=src .venv/bin/pytest -q
git diff --check
```

Each listed provincial command completed once for the final fingerprinted run. Equivalent sequential commands were also used for superseded run attempts, recorded below. Hash/source/cell/metric validation used the existing standard-library project functions and a read-only Python verification command; no source dataset was opened for rewriting.

## 5. Errors, corrections, and preserved superseded runs

Development failures and their disposition:

1. The first bounded Chonburi pilots failed before grid output creation: a vocabulary path was not resolved before `relative_to(ROOT)`; then tuple antecedents produced string-only handling errors in `_cell_counts` and `_describe`. The path is now resolved, and LHS processing accepts both raw delimited strings and normalized tuples. The focused pruning/grid tests passed after these changes.
2. An initial three-province calculation completed all 240 cells, but finalization stopped at the threshold figure with `NameError: name 'sev' is not defined`. This was fixed by explicitly summing retained counts across FATAL/MAJOR/MINOR. A regression test now creates the figure and verifies severity aggregation.
3. A later successful aggregation omitted hashes for 96 primary rule/trace files. The finalizer now includes all such files and refuses a partial index. The superseded run is retained unchanged and is not the final provenance record.
4. The aggregate comparison CSV did not initially expose an explicit target-variant label for 12,531 / 12,532 / 12,030. The output schema now records `target_variant`; the final run preserves all three named targets.

Superseded run IDs `paper-grid-af4da722bc4d-1be466ff13e2` (aggregate figure failure) and `paper-grid-af4da722bc4d-55c36d300c46` (incomplete primary-output fingerprint/target labels) remain as ignored local artifacts. They are not presented as final. No existing artifacts were overwritten. The final run ID binds the corrected source code and target/config/document hashes.

## 6. Complete grid findings

All **48/48 core cells** and **192/192 sensitivity cells** completed; total **240/240 COMPLETE**, zero incomplete/failed grid cells. Each province processed STEP-12 candidate rows without repeating Apriori: Bangkok 21,100 compound-RHS and 3,284 severity-only candidates; Chonburi 20,551 and 3,471; Nakhon Ratchasima 16,118 and 2,848.

Mainline raw / post-lift / post-F09 rule counts at support 0.01 and confidence 0.4:

| Province | Severity | Raw after support/confidence | After lift `>1` | After F09 pruning |
|---|---|---:|---:|---:|
| Bangkok | FATAL | 0 | 0 | 0 |
| Bangkok | MAJOR | 0 | 0 | 0 |
| Bangkok | MINOR | 21,100 | 17,543 | 12,604 |
| Chonburi | FATAL | 0 | 0 | 0 |
| Chonburi | MAJOR | 0 | 0 | 0 |
| Chonburi | MINOR | 20,551 | 17,142 | 11,207 |
| Nakhon Ratchasima | FATAL | 11 | 11 | 9 |
| Nakhon Ratchasima | MAJOR | 0 | 0 | 0 |
| Nakhon Ratchasima | MINOR | 16,107 | 13,762 | 9,545 |
| **Total** | — | **57,769** | **48,458** | **33,365** |

These counts are derived from local eligible event-record populations (Bangkok 5,112; Chonburi 3,140; Nakhon Ratchasima 2,404), not the paper's balanced affected-person rule populations. Counts are rule rows after the stated filters; they are not unique itemset or attribute counts.

For the nonempty severity/pruned groups at this operating point, the exact metric summary output records:

| Province / class | Rules | Support mean (min–max) | Confidence mean (min–max) | Lift mean (min–max) |
|---|---:|---|---|---|
| Bangkok / MINOR | 12,604 | 0.042767 (0.010172–0.919601) | 0.782668 (0.4–1.0) | 1.369590 (1.000100–38.988747) |
| Chonburi / MINOR | 11,207 | 0.037382 (0.010191–0.911465) | 0.751003 (0.4–1.0) | 1.378471 (1.000035–26.992983) |
| Nakhon Ratchasima / FATAL | 9 | 0.013034 (0.011231–0.016639) | 0.432213 (0.407407–0.456790) | 4.916643 (4.526668–5.070938) |
| Nakhon Ratchasima / MINOR | 9,545 | 0.034215 (0.010399–0.831115) | 0.707946 (0.4–1.0) | 1.508645 (1.000016–20.742019) |

The CSVs include raw, after-lift, and post-pruning class breakdowns and support/confidence/lift summaries for every threshold, province, variant, and class. No FATAL or MAJOR rules at the default threshold in Bangkok/Chonburi and no MAJOR rules in Nakhon is a negative local baseline finding; it is not evidence that such accidents do not occur.

## 7. Published-versus-local comparison

### Rule totals and U17

The local default-point totals are 57,769 raw, 48,458 after lift, and 33,365 after F09. The published Results-section provincial/severity targets total **12,531** pruned rows. Using the Conclusion's Bangkok MAJOR value 342 instead of Results' 341 yields **12,532**. Master Guide's **12,030** remains unsupported and is not the arithmetic sum of its own listed Results cells. All three target variants and their signed local differences are retained as separate aggregate rows in `published_rule_count_comparison.csv`; none is designated an authoritative target. U17 remains open.

At the per-cell Results targets, local counts are: Chonburi FATAL 0/0 vs raw/pruned 460/302; Chonburi MAJOR 0/0 vs 470/248; Chonburi MINOR 20,551/11,207 vs 4,684/3,481; Bangkok FATAL 0/0 vs 322/246; Bangkok MAJOR 0/0 vs 543/341 (Conclusion alternative 342); Bangkok MINOR 21,100/12,604 vs 5,288/4,472; Nakhon FATAL 11/9 vs 987/688; Nakhon MAJOR 0/0 vs 258/141; Nakhon MINOR 16,107/9,545 vs 3,485/2,612. Here local raw is before lift and local pruned is after lift plus F09; the distinct filtering stages are recorded in the CSV. Population, severity unit, snapshot, feature vocabulary, and possibly method differ, so these are numerical diagnostics, not like-for-like validation.

### Table IV and Figure 4

The Table IV published Chonburi-FATAL targets (confidence order 0.4 / 0.5 / 0.6 / 0.7) are support 0.01: 18/10/10/10; 0.02: 9/8/8/7; 0.03: 7/7/7/6; 0.04: 6/5/5/5. The independent local baseline has zero Chonburi FATAL CARs throughout the evaluated grid, so local count candidates are zero for both compound-RHS and severity-only variants. Whether the paper's unit is attributes or antecedent/LHS combinations remains U16-open; comparisons are labeled candidates, not resolved interpretations.

The STEP-05 visually transcribed Figure 4 point targets for confidence 0.4 / 0.5 / 0.6 / 0.7 are: support 0.01: 460/279/205/73; 0.02: 189/146/109/33; 0.03: 82/53/42/6; 0.04: 70/41/30/3. Local Chonburi-FATAL raw counts are zero at these points. Figure 4 is therefore not numerically reproduced by this unresampled baseline. The paper PDF was not independently re-rendered during this step; the documented STEP-05 visual evidence is the target authority used here.

### Tables V–VII and published examples

All 30 visually verified published examples are retained in `published_example_rules_comparison.csv`. Their local status is `NOT_COMPARABLE_NO_AUTHOR_TOKEN_CROSSWALK`, with local metric fields blank rather than zero. The author's abbreviated category codes cannot be mapped to the local identity-hash/direct-map vocabulary without resolving U03/U06/U08. Published supports/confidences/lifts were not altered or guessed.

## 8. Positive, negative, and unresolved findings

- **Positive:** deterministic rule-side normalization, exact count-based metric arithmetic, frozen F09 comparator, fixed-set tie behavior, per-candidate witness trace, exact inclusive/strict boundary handling, all 240 grid cells complete, all 48 primary pruned outputs and traces materialized, all source/upstream/output hashes verified.
- **Negative:** default unresampled local rule counts materially differ from published counts; Chonburi FATAL rules are absent from this baseline; 30 example rules cannot be compared token-wise; local unresampled counts cannot establish the author's balanced rule output.
- **Open:** U01–U19 evidence classifications remain unchanged. Particularly, U01 source snapshot; U02 retained attributes; U03 group mappings; U04 event/person severity semantics; U06 missing/other; U08 132-feature vocabulary; U09 invalid synthetic categorical representation; U10 sampler settings; U11 Apriori identity/constraints; U12 boundaries; U13 consequent policy; U14 lift stage; U15 author's pruning comparator; U16 Table IV counting unit; U17 conflicting targets; U18 example inconsistencies; and U19 printed support equation remain unresolved as author facts. Exact author reproduction is still blocked. The balanced SMOTE branch remains blocked and no Spark extension ran.

## 9. Issue and historical traceability audit

U01–U19 are all cross-referenced in the appended STEP-13 section of `docs/DECISION_LOG.md`, preserving their original STEP-06 states, first observed step, affected stages, and STEP-13 evidence/outcome. This STEP-13 log preserves its own positive findings, negative findings, failed pilots, corrections, superseded runs, exclusions, resource observations, and output fingerprints.

Available operational logs cover BDA-STEP-01, -02, and -04 through -12. No standalone BDA-STEP-03 implementation log exists; its retrospective work appears in `docs/PROGRESS.md` and reconciliation notes. Prior exact command strings or transient failure details not contained in existing records remain `UNKNOWN`. This is a documentation limitation, not a basis to invent history. No previous historical log was rewritten or removed.

## 10. Tests and validation

- `tests/test_pruning.py`: 7 tests for strict consequent supersets, confidence/lift equality and tie ordering, incomparable rules/different antecedents, duplicate sides/provenance, dominance chains/fixed-set witness, overlap rejection, and inconsistent duplicate counts.
- `tests/test_grid.py`: exact inclusive/strict threshold boundaries, deterministic count-based filtering, 30-row published-example ledger parsing, and threshold SVG creation/severity aggregation.
- Targeted suite: 11 passed. Full repository suite: **65 passed**, with 14 Matplotlib/PyParsing deprecation warnings; no test failures.
- Source manifest: six raw SHA-256 fingerprints reverified by `verify_manifest_sources`; source ID unchanged.
- Grid: all 240 rows COMPLETE; 48 core, 192 sensitivity; no candidate truncation or incomplete cell.
- Output fingerprinting: 118 files indexed (10 aggregate products, 96 primary rule/trace files, 12 provincial summaries); every size and SHA-256 matched the final manifest.
- Primary exact metric/accounting audit: 48 cell CSV/trace pairs and **231,025 retained rules** checked. Each support/confidence/lift serialized value agrees with the exact count-derived Fraction within 1e-14 display-conversion tolerance; every mainline retained rule satisfies strict lift >1; trace length agrees with after-lift candidate count; retained count agrees with the cell summary. Zero validation discrepancies.
- `git diff --check`: PASS after documentation changes (final check recorded below on completion).
- Raw CSVs were only rehashed; no raw, STEP-11, or STEP-12 input was written. No dependencies were installed; no Spark job, preprocessing, resampling, or extension experiment ran.

## 11. Resource and runtime observations

Runs were strictly sequential. WSL `MemAvailable` at province starts stayed around 3.52 GiB and ended around 3.45–3.48 GiB; no resource stop fired. Python process peak RSS was Bangkok 117.95 MiB, Chonburi 114.07 MiB, Nakhon Ratchasima 94.60 MiB. Province compute elapsed times were Bangkok 62.149 s, Chonburi 70.336 s, Nakhon Ratchasima 35.523 s (total about 168.0 s). The process memory figures do not include any other unrelated system process.

## 12. Files created or modified

- Created: `src/bda_arm/reproduction/pruning.py`, `src/bda_arm/reproduction/grid.py`, `tests/test_pruning.py`, `tests/test_grid.py`, and this log.
- Updated: `experiments/paper_targets.yaml`, `docs/TECHNOLOGY_USAGE.md`, `docs/PROGRESS.md`, and `docs/DECISION_LOG.md` (append-only STEP-13 cross-reference).
- Generated ignored outputs: `results/paper_reproduction/paper-grid-af4da722bc4d-7fae795de76c/`; `visualizations/paper_reproduction/paper-grid-af4da722bc4d-7fae795de76c/`; `artifacts/manifests/paper_grid_paper-grid-af4da722bc4d-7fae795de76c.json`.
- Superseded ignored outputs from failed/superseded run IDs listed in Section 5 remain untouched and are not authoritative.
- Not modified: source datasets, prior STEP-11/12 implementation/artifacts, package lock/environment, Spark extension, Git history/remotes/branches.

## 13. Git and final status

Branch remains `master`; HEAD remains `d61fabada4ff317eb76b9ece2530fa25fbc842f5`. No commit, push, branch switch, or remote edit occurred. Initial pre-existing STEP-10–12 changes remain; STEP-13 adds the source/tests/docs above. Final `git status --short --branch` and `git diff --check` are reported in the handover response.

## 14. Next action and operational-step mapping

S29–S31 are complete for the labeled independent baseline. The next Master Guide section is **S32 — Validate research gap and extension requirements**; it depends on S31 and a related-work review. That review was not performed here. The task sequence calls the next operational ticket BDA-STEP-14, so **BDA-STEP-14 / S32** is the suggested handoff only after explicit approval and prerequisite review.

There is a repository planning-label mismatch that must remain visible: `docs/IMPLEMENTATION_PROTOCOL.md`'s older backlog maps BDA-STEP-14 to S20/S21 and BDA-STEP-20 to S30/S31, while the executed task sequence assigns BDA-STEP-13 to S29–S31. This audit did not edit or silently renumber the frozen protocol. The owner should approve/reconcile the next operational ID before a new step log is created. This is a ticket-label/documentation gate, not an obstacle to the completed S29–S31 results.

This does not mean the extension or author-exact reproduction is ready to be claimed. Keep the balanced SMOTE branch blocked until synthetic categorical validity is resolved, and preserve the unresolved source/mapping/target issues in any later comparison.
