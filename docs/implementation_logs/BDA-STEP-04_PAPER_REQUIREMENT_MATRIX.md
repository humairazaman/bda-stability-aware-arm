# BDA-STEP-04 — Original Paper Requirement Matrix

## Identity, date and phase

- Operational ID: BDA-STEP-04.
- Master Guide ID: S01 — Verify paper-to-requirement matrix.
- Date: 16 November 2026 (Asia/Karachi client date).
- Phase: research analysis and documentation.
- Final status: documentation delivered; S01 PARTIAL due to explicit visual/local-source verification limits. No empirical reproduction certified.

## Objective and initial conditions

Produce a traceable specification, numerical-target ledger and open issue register before scientific implementation. Existing environment setup and source-file inventory were recorded; original-paper and extension experiments had not started.

Initial branch: master; HEAD9c747e6ebeb49abfc363c37dab8002ef761d1e5e.
Initial git status: modified docs/PROGRESS.md; untracked AGENTS.md and docs/implementation_logs/. These pre-existing changes were preserved.

Available STEP-01 and STEP-02 retrospective logs and STEP-03 progress/conversation records were read. No existing PAPER_ANALYSIS.md or DECISION_LOG.md was found in the project inventory.

## Inputs and dependencies

Read AGENTS.md, docs/PROGRESS.md, existing implementation logs, configs/environment.yaml, project inventory, Master Guide Part2/S01/S02, and external reference inventory. Original scientific reference is the Kuptabut & Songleknok paper; guide Version1.0 organizes dependencies only.

Local paper:
`/mnt/c/Users/PMLS/Desktop/MS/3rd-Semester/big data/Project/project-guide/1.Association Rule Mining of Road Traffic Accidents in Thailand.pdf`.
Publisher source: https://etasr.com/index.php/ETASR/article/download/12933/5771.

## Commands and actions performed

- cat reads of context/documentation; rg --files project inspection.
- git status --short --branch; git rev-parse HEAD.
- sed reads of guide Part2/S01/S02 and ls reference inventory.
- Read-only Python standard-library inspection of available PDF libraries, local PDF/protected-file hashes and raw-file metadata. No raw CSV contents read.
- Web open of the publisher original PDF and targeted page text; screenshot attempts for Figures1–4/tables/equations failed.
- Documentation writing through inline Python; no implementation script or experimental code file created.
- Full documentation re-read, issue/table coverage review, target arithmetic checks, protected-file/raw-metadata comparison, git diff --check and final Git status inspection. Final command results are retained in the STEP-04 conversation.

## Files created or modified

Created:
- docs/PAPER_ANALYSIS.md
- docs/DECISION_LOG.md
- docs/implementation_logs/BDA-STEP-04_PAPER_REQUIREMENT_MATRIX.md

Updated only after reviewing the above:
- docs/PROGRESS.md

No other project or reference file was authorized for changes.

## Actual findings

Twenty matrix components cover dataset scope, attributes, mappings, severity, missingness, one-hot, sampling, mining, CARs, metrics, threshold grid, pruning and evaluation. Tables I–VII and Figures1–4 have explicit evidence/experiment mappings. Thirty example rules and their extracted decimals are recorded.

U01–U16 remain OPEN; U17 adds rule-count target conflicts, U18 example/prose inconsistencies, and V01 local/visual evidence certification.

New numerical finding: guide12030 retained is inconsistent with nine Results-based cells, which sum to12531. Bangkok MAJOR=341 in III.B.2 but342 in Conclusion, giving alternate total12532. The derived selected provincial total24037 is not a local dataset validation.

Published methods are association analysis; future CBA predictive evaluation is explicitly future work on p9. No classifier accuracy, causal effect, or Spark use is attributed to the original study.

## Issues encountered and root-cause analysis

Local PDF readers/libraries were unavailable; installations are prohibited. Publisher original-paper text was readable, but screenshot rendering failed (cache miss). Thus equations have corrupted extracted glyphs and figure details cannot be certified. Local/publisher byte identity is not established. The prior audit's source-access limitation persists.

The paper omits important reproducibility details and contains target/prose inconsistencies. Their causes cannot be determined from text alone; no typo correction, seed, category map or algorithm parameter was invented.

## Resolution applied

Documented readable evidence, per-component status and downstream gates. Kept both conflicting target variants and corrected only the derived aggregate in the analysis, without modifying external sources. Marked visual-dependent content for certification. No scientific issue was marked resolved.

## Remaining unresolved issues

See DECISION_LOG.md U01–U18/V01. Highest-priority future S02 investigations are source snapshot, complete mappings, synthetic one-hot handling, RHS policy and pruning. Source CSV profiling and provenance remain separate approved tasks.

## Validation and evidence locations

PAPER_ANALYSIS.md contains source/page citations, complete table/figure ledger, [P]/[D]/[U] labels, target decimals and derived arithmetic. DECISION_LOG.md contains descriptions, evidence, impact, downstream steps, severity, proposed sources and next actions for every U issue.

Metadata comparison covers six raw CSV names/sizes/modification times and does not substitute for source byte hashes. Protected/reference file hashes are compared before/after. No CSV parsing, preprocessing, Spark/Apriori execution, package installation, Git mutation, or S02 investigation occurred.

Full S01 verification is not claimed while V01 is open. Documentation review is a bounded validation, not a research experiment.

## Next recommended step and approval checkpoint

Request explicit approval for S02 issue investigation and a way to complete V01 through available permitted document-reading capability. Do not start S02 or any dependent algorithm work automatically. Operational STEP-04 is the S01 analysis record; the two identifier systems remain distinct.
