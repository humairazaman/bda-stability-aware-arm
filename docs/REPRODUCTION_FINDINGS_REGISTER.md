# Reproduction Findings and Issue Register

This register consolidates findings recorded in BDA-STEP-01 through BDA-STEP-14. It preserves prior issue IDs and distinguishes verified implementation behavior from author-reproduction status. The `DECISION_LOG.md` remains the full historical, evidence-linked issue record; this report is a navigational synthesis and does not close or rewrite any earlier item.

## 1. Master issue register U01–U19

| Issue | First recorded | Current evidence and disposition | Author-exact state | Evidence / next evidence needed |
|---|---|---|---|---|
| U01 Source snapshot | STEP-04/06 | Six current annual files are fingerprinted under source ID `c68682…db45`; 149,906 rows. This does not identify the authors' historical byte snapshot. | BLOCKED | STEP-08/09 and `raw_sources.json`; obtain authenticated author snapshot/version or acquisition metadata. |
| U02 Nine versus ten retained attributes | STEP-04/06 | Paper prose says 10 after excluding 28 of 37; Table II lists 9 entries and 8 predictors plus severity. No tenth field was invented. | BLOCKED | `PAPER_ANALYSIS.md` Table II and paper pp. 3–5; author feature list or code needed. |
| U03 Category grouping maps | STEP-04/06 | The local pipeline uses evidence-supported direct mappings and deterministic identity categories where full author maps are unavailable. Location 63→25 and collision 92→30 were not forced. | BLOCKED | STEP-11/14 evidence and paper Table II; complete author mappings/codebook needed. |
| U04 Severity unit and priority | STEP-04/06 | The independent pipeline labels source/event records; Table I/III report persons. Missing 2019 injury subtypes remain unknown rather than zero. | BLOCKED | STEP-11 categorical/severity outputs; author unit, mixed-outcome and priority policy needed. |
| U05 Time/date precision and boundaries | STEP-04/06 | Independent parser/bin policies are versioned; 9,357 values parse only as unambiguous M/D/YYYY in a separate recovery branch. Ambiguous slash dates remain unchanged. | RECONSTRUCTION DECISION PROPOSED; AUTHOR POLICY OPEN | STEP-11/14 logs; source date-format metadata or author parsing rules needed. |
| U06 Missing/other handling | STEP-04/06 | Missing factor blocks are retained as missing/all-zero predictors and not imputed. The exact paper row/column and “other” policy remains unavailable. | RECONSTRUCTION DECISION PROPOSED; AUTHOR POLICY OPEN | STEP-12 factor-missingness audit; author preprocessing code needed. |
| U07 Multi-vehicle and multi-cause policy | STEP-04/06 | Local events are preserved as one source record; no record explosion was applied. The paper's aggregation semantics remain unknown. | RECONSTRUCTION DECISION PROPOSED; AUTHOR POLICY OPEN | STEP-11 source-preserving category records; author unit/aggregation logic needed. |
| U08 132 encoded attributes | STEP-04/06 | Local predictor vocabulary has 185 dimensions. No padding or arbitrary merging was used to target 132. | BLOCKED | STEP-11 vocabulary and paper p. 4; complete author encoded feature vocabulary needed. |
| U09 Fractional synthetic one-hot handling | STEP-04/06 | STEP-12 arrays were independently measured and found to contain fractional values and invalid multi-active factor blocks; they were excluded from mining. | BLOCKED for author branch; diagnostic failure VERIFIED | STEP-12/14 manifests and diagnostics; author categorical synthesis/post-processing behavior needed. |
| U10 Resampling parameters | STEP-04/06 | An independent SMOTE-Tomek diagnostic used the frozen project settings; Step-14 ROS is a separate complete-row duplication sensitivity. Neither is asserted as author-exact. | BLOCKED | STEP-12/14 configs and logs; author version, seed, strategy, neighbors and Tomek behavior needed. |
| U11 Apriori implementation | STEP-04/06 | Independent full-length mlxtend search used support 0.01, `max_len=None`, low-memory mode and exact recount; no truncation. | RECONSTRUCTION DECISION EXECUTED; AUTHOR POLICY OPEN | STEP-12 run manifests/itemsets; author library, constraints and output needed. |
| U12 Threshold inclusivity | STEP-04/06 | STEP-13 and STEP-14 ran explicit inclusive mainline and strict-boundary sensitivities across the complete grids. This does not reveal the author's boundary operator. | RECONSTRUCTION SENSITIVITY COMPLETE; AUTHOR POLICY OPEN | STEP-13/14 grid manifests and threshold CSVs; author code or boundary examples needed. |
| U13 CAR consequent interpretation | STEP-04/06 | Compound-RHS mainline and severity-only sensitivity were separately evaluated. Published examples do not support a single unambiguous consequent policy. | RECONSTRUCTION SENSITIVITY COMPLETE; AUTHOR POLICY OPEN | STEP-12/13/14 rule ledgers; author CAR generator needed. |
| U14 Lift filter | STEP-04/06 | Strict lift >1 was applied in the frozen independent mainline with counts recorded before/after; no evidence resolves author's exact stage or boundary. | RECONSTRUCTION DECISION EXECUTED; AUTHOR POLICY OPEN | STEP-13/14 manifests and count tables; author implementation needed. |
| U15 Pruning comparator and ties | STEP-04/06 | Independent F09 uses same antecedent, strict consequent superset, no-lower confidence/lift, fixed candidate set, exact comparisons and per-rule witness trace. | RECONSTRUCTION DECISION EXECUTED; AUTHOR POLICY OPEN | STEP-13/14 pruning traces; author comparator/tie code needed. |
| U16 Figure source data / Table IV unit | STEP-04/06 | Figure 4's 16 labels are transcribed; Figures 2/3 have no exact bar labels. Table IV caption/prose conflict between attribute and LHS-combination units. | NONBLOCKING OPEN for current analysis | STEP-05 visual record and STEP-13/14 comparisons; author plotting data/Table IV definition needed. |
| U17 Published rule-count totals | STEP-05 | Results cells sum to 12,531; Conclusion's 342 variant gives 12,532; guide's 12,030 is unsupported and inconsistent with listed cells. All are retained. | OPEN; no canonical target selected | STEP-05, STEP-13/14; authoritative correction/full rule ledger needed. |
| U18 Example-rule/prose consistency | STEP-04/06 | Thirty published examples are indexed; local examples remain token-incomparable. Internal text/metric issues remain in the original evidence ledger. | NONBLOCKING OPEN | STEP-05 and STEP-13 ledger; author token map and corrections needed. |
| U19 Printed support equation | STEP-04/06 | Equation (1) visibly uses record-set union while verbal itemset support implies joint occurrence. Local calculations use joint occurrence as a labeled independent interpretation. | BLOCKED for author-exact metric claim | STEP-05 equation record and STEP-06 issue analysis; author clarification or corrected equation needed. |

## 2. Verified positive findings

1. The six original annual CSV files have unique year-to-file mappings and unchanged SHA-256 fingerprints in the current source manifest. The profiler read them in strict UTF-8-with-BOM mode, found 149,906 data records, and reported zero malformed-width records.
2. Source-preserving canonical ingestion accounted for all 149,906 records. The 21,052 all-empty 2019 rows were preserved. Repeated 2023 event identifiers were audited and not deduplicated.
3. Exact province-name selection accounted for 23,862 local records. The 20,632 classifiable and 3,230 unclassified records were kept distinct; no absent injury fields were zero-imputed.
4. The frozen eligible population contains 10,656 rows; its disjoint partition is 10,656 eligible + 9,357 invalid-month + 619 missing vehicle + 3,230 pre-2020 = 23,862 selected rows.
5. The complete STEP-13 unresampled grid is 240/240; the STEP-14 two-population ROS grid is 480/480. Run manifests declare no incomplete cells and index final outputs.
6. All six ROS matrices passed categorical binary/factor/class/lineage checks and deterministic repeat-seed checks. They duplicate source rows and are explicitly not SMOTE-Tomek.
7. Final STEP-11 through STEP-14 source/output indexes were rechecked by the STEP-15 report builder. Nine new report figures were rendered as both PNG and SVG.

## 3. Negative findings and limitations

1. The local source count is 20,873 above the paper's reported 129,033, and historical source snapshot identity is unknown.
2. Local selected source rows are not the paper's affected-person unit (23,862 versus 24,037); these totals are not directly comparable.
3. The local source-record representation has 185 predictor dimensions versus the paper's 132.
4. The STEP-12 SMOTE-Tomek diagnostic is not a valid categorical transaction representation and was not mined.
5. 9,357 date-gate exclusions are plausibly recoverable under M/D parsing, but using them changes a separately labeled sensitivity population. A further 429 fail the unchanged vehicle gate.
6. Unresampled and ROS rule counts differ from published targets. Population and method mismatches prevent interpreting numerical proximity as validation.
7. Table V–VII examples cannot be token-matched because there is no author category crosswalk. Figures 2–3 lack readable exact values. Table IV counting semantics remain unclear.
8. The paper and guide retain the conflicting 341/342 Bangkok major result and 12,030 versus derived 12,531/12,532 totals.

## 4. Operational audit and error/correction chronology

| Step | Positive/negative finding, failure, correction, or limitation | Traceability |
|---|---|---|
| BDA-STEP-01 | Read-only repository/environment/source/guide audit. Remote reachability was not proof of current remote state; exact command record was not persisted. | `implementation_logs/BDA-STEP-01_REPOSITORY_AUDIT.md`; historical details not present are UNKNOWN. |
| BDA-STEP-02 | Permanent root instructions were configured. Historical commit/push is not claimed. | `implementation_logs/BDA-STEP-02_AGENTS_CONFIGURATION.md`. |
| BDA-STEP-03 | Progress/docs reconciliation is represented retrospectively; no standalone step log exists. | `PROGRESS.md`; exact command history UNKNOWN. |
| BDA-STEP-04 | Paper matrix and U01–U16 issue register drafted. Initial figure/table verification was partial. | `PAPER_ANALYSIS.md`, `DECISION_LOG.md`, STEP-04 log. |
| BDA-STEP-05 | Visual source check closed the rendering limitation for Tables I–VII, Figures 1–4 and equations. U17/U18 contradictions were retained rather than resolved. | STEP-05 log and paper analysis §9. |
| BDA-STEP-06 | U01–U19 classified; controlled reconstruction decisions and early/later implementation gates separated. | STEP-06 log and decision log. |
| BDA-STEP-07 | Protocol and handoff frozen; author assumptions remained explicitly unresolved. | STEP-07 log and `IMPLEMENTATION_PROTOCOL.md`. |
| BDA-STEP-08 | Six-file manifest created and source ID fixed. URL/acquisition dates remain UNKNOWN. | STEP-08 log and `raw_sources.json`. |
| BDA-STEP-09 | Strict streaming CSV profile found UTF-8 BOM, 149,906 parsed rows and schema differences. No raw data was changed. | STEP-09 log and `results/dataset_profile/<source_id>/`. |
| BDA-STEP-10 | Two canonical artifact versions exist; final selected artifact `...79e4fe83` is referenced by downstream runs. Event identity unresolved; duplicated IDs were not deduplicated. | STEP-10 log/manifests. |
| BDA-STEP-11 | Independent preprocessing generated 185 dimensions and exposed 3,230 unclassified 2019 events. 2019 field semantics and source maps remain blockers. | STEP-11 log and artifact manifest. |
| BDA-STEP-12 | SMOTE arrays failed categorical validity. The unresampled full Apriori/CAR baseline completed. Two earlier run attempts remain preserved; final run is `...af4da722bc4d`. | STEP-12 log/manifests. |
| BDA-STEP-13 | First grid pilots failed on unresolved path and tuple LHS handling; a figure finalizer failed on an undefined severity variable; a later manifest omitted rule/trace hashes and target variants. Corrections were regression-tested; final run is `...7fae795de76c`. | STEP-13 log; failed/superseded outputs retained and not used as final evidence. |
| BDA-STEP-14 | Recovery pilot had a vocabulary shape error and later exposed a month-token validator mismatch; aggregate finalization paths were also corrected. Final run passed 480 cells and indexed 271 outputs. 429 rows still fail vehicle gate. | STEP-14 log; incomplete pilot `...dd76a5fc37a0` retained and excluded. |
| BDA-STEP-15 | Initial report run hit a CSV field-name mismatch for Figure 4 and Matplotlib reported missing Thai glyphs in default font. The code now reads `local_raw_before_lift`, uses field-position labels for figure rendering and reran successfully. One Matplotlib `tight_layout` compatibility warning remains for the heatmap/colorbar figure. | `src/bda_arm/reproduction/final_report.py`, final report manifest and this step log. |

## 5. Claim-state summary

- **COMPLETED IMPLEMENTATION:** BDA-STEP-08–14 deliver the documented source inventory, profiling, canonical ingestion, independent preprocessing, diagnostics/mining, grids and balancing sensitivities.
- **VERIFIED INDEPENDENT RECONSTRUCTION:** the final manifests and summaries support the counts and validations reported in the final paper report.
- **NOT REPRODUCED:** exact author historical snapshot, category/132-column map, Table I/III population equivalence, author SMOTE-Tomek outputs, exact author rule counts and Table V–VII token matches.
- **BLOCKED AUTHOR-EXACT:** multiple U01–U19 requirements remain open; no result in STEP-15 closes them.
- **NOT STARTED:** Master Guide S32 and the Spark stability-aware extension.
