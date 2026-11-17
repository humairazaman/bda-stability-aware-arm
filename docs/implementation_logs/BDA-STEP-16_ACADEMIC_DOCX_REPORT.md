# BDA-STEP-16 — Academic DOCX Report

## 1. Step identity and status

- **Operational ID:** BDA-STEP-16
- **Master Guide mapping:** Final synthesis/documentation after the BDA-STEP-01–15 reproduction attempt; no Master Guide S32 or extension work was performed.
- **Date / phase:** 17 November 2026 / academic reporting
- **Status:** **VERIFIED for editable DOCX package generation, structural validation, required-content checks, and final v3 figure embedding.** Visual page rendering was not available in the environment.
- **Output:** `reports/BDA_Original_Paper_Reproduction_Complete_Report.docx`
- **Output size:** 729,366 bytes
- **Research status:** independent reconstruction documented; author-exact reproduction remains blocked by U01–U19 and publication/methodology gaps.

## 2. Objective and initial conditions

The objective was to produce one editable, professional academic report consolidating the verified BDA-STEP-01–15 evidence, final v3 experiment manifests and figures, while preserving the distinction between author-reported methods, independent reconstruction choices, and unresolved issues.

The existing final synthesis, issue register, reproducibility summary, cumulative technology table, progress tracker, decision log, implementation records and final v3 result/figure directories were inspected. Branch was `master` at HEAD `d61fabada4ff317eb76b9ece2530fa25fbc842f5`; the worktree already contained uncommitted work through STEP-15 and a pre-existing untracked `test.py`. No pre-existing changes were overwritten.

The final v3 manifest was read from `results/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/final_report_manifest.json`. It records source-manifest PASS, STEP-11 30 outputs/0 mismatches, STEP-12 41/0, STEP-13 118/0 with 240/240 complete cells, STEP-14 271/0 with 480/480 complete cells, and 33 final report products. The six source hashes were independently rechecked against `artifacts/manifests/raw_sources.json`; all matched.

## 3. Inputs and evidence used

- `AGENTS.md`
- `docs/PAPER_REPRODUCTION_FINAL_REPORT.md`
- `docs/REPRODUCTION_FINDINGS_REGISTER.md`
- `docs/REPRODUCIBILITY_SUMMARY.md`
- `docs/TECHNOLOGY_USAGE.md`
- `docs/PROGRESS.md`
- `docs/DECISION_LOG.md`
- Existing BDA-STEP-01, -02 and -04 through -15 implementation records; BDA-STEP-03 has no standalone log and is represented retrospectively in project documentation.
- Final v3 manifest and comparison tables under `results/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/`.
- Nine final v3 PNG/SVG pairs and caption files under `visualizations/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/`.
- Original paper claims and visual-verification record as preserved in the paper analysis and BDA-STEP-05 evidence log. The paper was not re-rendered in this step.

## 4. Actions and implementation

The environment did not have `python-docx`, LibreOffice, or another DOCX rendering utility available. No package was installed. A temporary generator at `/tmp/build_bda_step16.py` used Python standard-library `zipfile`, `xml.etree.ElementTree`, `struct`, and `zlib` to create a WordprocessingML package. The generator was kept outside the repository; no report-generation source module was added to the project.

The report uses A4 page size, Times New Roman 11 pt body text, numbered heading styles, margins, running header, page-number field, a Word-compatible TOC field, numbered captions, and fixed-width tables constrained to the portrait text width. It contains 20 numbered content sections, 15 tables, and nine embedded PNGs copied byte-for-byte from the final v3 figure directory. It includes the full U01–U19 issue list, project/guide crosswalk, technology-use summary, outcome distinctions, and chronology of recorded errors and resolutions.

## 5. Numerical evidence and principal report findings

The report uses the final v3 source-profile and comparison tables. Verified headline values include:

- 149,906 local annual source records versus the paper-reported 129,033 national records; source-vintage equivalence is unresolved.
- Annual records: 2019 40,246; 2020 21,239; 2021 20,062; 2022 20,566; 2023 23,841; 2024 23,952.
- Exact-province selection: 23,862 local source records; 20,632 classifiable; 10,656 in the frozen eligible mining population.
- Frozen mutually exclusive population partition: 10,656 eligible; 9,357 invalid-month parse; 619 missing vehicle; 3,230 pre-2020.
- Baseline default point: 57,769 raw / 48,458 after lift / 33,365 after F09 pruning.
- Frozen ROS default point: 18,432 / 18,432 / 9,765. Recovered-month ROS: 12,487 / 12,487 / 8,084.
- Grid completion: 240/240 unresampled and 480/480 across two ROS sensitivities.
- Published pruned count discrepancy retained: Results cells 12,531; Conclusion variant 12,532; Master Guide 12,030 unsupported. Bangkok MAJOR values 341 and 342 remain distinct.

Table I source persons and local source-record counts are labeled as different units. Table III comparisons are explicitly numerical only because the local branch uses ROS, not the authors' SMOTE-Tomek method. The paper’s U01–U19 issues remain open as author-evidence questions; independent methods are not labeled as author resolutions.

## 6. Files created or modified

Created:

- `reports/BDA_Original_Paper_Reproduction_Complete_Report.docx`
- `docs/implementation_logs/BDA-STEP-16_ACADEMIC_DOCX_REPORT.md`

Updated by appending:

- `docs/PROGRESS.md`
- `docs/TECHNOLOGY_USAGE.md`

No source code, configurations, requirements, raw data, existing results, figures, or experiment manifests were changed.

## 7. Validation performed

A standard-library validation script:

1. Reopened the DOCX as a ZIP package and passed `ZipFile.testzip()`.
2. Parsed all XML and relationship parts with `xml.etree.ElementTree`.
3. Confirmed the required content sections and evidence terms, 20 numbered report sections plus the TOC, and 15 tables.
4. Confirmed all nine embedded images have valid relationships and are byte-for-byte identical to the corresponding final v3 PNGs.
5. Checked PNG signatures and every chunk CRC in the embedded image bytes.
6. Confirmed a Word-compatible TOC field and verified every table grid fits the configured portrait text width.
7. Rehashed all six source CSVs against the existing source manifest; all matched.
8. Ran `git diff --check`; it passed.

The existing STEP-15 repository suite result of 81 passed/14 deprecation warnings is cited as prior evidence; it was not rerun because STEP-16 changed no code and the task was documentation-only.

## 8. Issues, root cause and resolution

- **DOCX library unavailable:** `python-docx` and renderers were absent. Root cause was the existing environment/package set. The document was generated using standard-library OpenXML without installing anything.
- **Visual page rendering unavailable:** LibreOffice/Word-compatible renderer was absent. Structural package and table-width checks passed, but exact pagination, font substitution, and page-by-page visual overflow could not be independently checked in this environment. The TOC is a Word field and may need updating in Word to populate page numbers.
- **Final figure order:** the report places the threshold heatmap in the methodology section before the branch comparison and ROS population figures. Validation maps each relationship to its exact source image; no image was substituted.

No unresolved numerical value was silently corrected and no prior artifact was overwritten.

## 9. Remaining limitations

- Word-compatible rendering and printed page count are not verified here; visual pagination should be checked when opened in a DOCX renderer.
- The table of contents field may require a Word “Update Field” action to populate page numbers.
- The report is a research-style project artifact; no author, institution, or affiliation was invented.
- Author-exact reproduction remains blocked by unresolved U01–U19 evidence and publication inconsistencies.

## 10. Final status and next step

**BDA-STEP-16 is VERIFIED for DOCX package generation and structural/content/image validation.** No research experiment or Spark extension was started. The DOCX is editable and located at `reports/BDA_Original_Paper_Reproduction_Complete_Report.docx` (729,366 bytes). No commit or push was made.

Next action: open the DOCX in Microsoft Word or another compatible renderer, update the TOC field, and visually inspect pagination/table readability if a rendered proof is required. This does not authorize scientific implementation or Master Guide S32.
