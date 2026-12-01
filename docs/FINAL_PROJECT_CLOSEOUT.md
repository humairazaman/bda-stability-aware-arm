# Final Research and Repository Closeout

**Closeout date:** 29 November 2026  
**Repository:** `/home/humaira/projects/bda_stability_aware_arm`  
**Git branch / HEAD:** `master` / `a6067e8babe891684009a6309facf81faa961ec0`  
**Closeout state:** Scientific implementation complete within the bounded scopes below; author-exact Paper 1 reproduction and genuinely prospective 2026 timing remain unverified.

## Research objectives

1. Reconstruct the reported Thailand road-accident association-rule workflow as faithfully as available evidence permits, while separating author facts from independent reconstruction choices.
2. Evaluate cross-regional consistency/stability-aware rule selection with Spark FP-Growth, a fixed candidate budget, held-out-region evaluation, and matched calendar-window temporal evidence.
3. Preserve data provenance, immutable source inputs, versioned outputs, and traceable validation evidence.

## Final status by phase

| Phase | Final status | Evidence and qualification |
|---|---|---|
| Paper 1 reproduction | **VERIFIED INDEPENDENT RECONSTRUCTION; AUTHOR-EXACT REPRODUCTION BLOCKED** | BDA-STEP-08–16 and final v3 report are complete. The reported national/provincial counts, category vocabulary, sampling details, rule totals and some printed targets cannot be established as author-equivalent. U01–U19 remain open. |
| Spark FP-Growth regional-stability extension | **IMPLEMENTED AND VERIFIED for the recorded local snapshot and bounded protocol** | Main FP-Growth, regional metrics, four locked selection methods, held-out evaluation, comparisons, analysis and repeatability have PASS manifests. This is an empirical evaluation of selection criteria, not a new mining algorithm or a superiority result. |
| Registered sensitivity campaign | **COMPLETE / VERIFIED, descriptive only** | Main plus seven registered branches are accounted for; 17 campaign outputs are indexed and verified. Inference was not run. Sensitivity choices are secondary/post-hoc relative to opened main outcomes. |
| Experiment A — 2025 | **VERIFIED for full-year eligible 2025 snapshot** | 5,178 eligible records: Bangkok 2,544; Chonburi 1,513; Nakhon Ratchasima 1,121. Rule set and thresholds were frozen. This does not prove publisher snapshot completeness or prospective acquisition. |
| Experiment B — 2026 | **VERIFIED for partial-year YTD Jan–Oct evaluation** | 3,854 eligible records: 1,915 / 1,078 / 861 by province. Status remains `PARTIAL_YTD_JAN_OCT_2026`. Acquisition date and source cutoff are unknown; prospective timing is not independently verified. |
| Experiment C — initial spatial × temporal run | **VERIFIED within original scope; temporal axis insufficient** | The initial run correctly retained 190 rules as temporally insufficient because 2025 full-year and 2026 Jan–Oct windows did not match. Its historical result is superseded for matched-window classification by the separate final run below. |
| Matched 2025 Jan–Oct vs 2026 Jan–Oct | **VERIFIED** | 4,282 eligible 2025 and 3,854 eligible 2026 records; 190 frozen fold-rule records; all output fingerprints verified. Results are descriptive and retain insufficient-evidence cases. |

## Final headline findings

### Paper 1 independent reconstruction

- The six 2019–2024 source files contain 149,906 parsed records. The paper reports 129,033 national records; the local source snapshot is 20,873 records higher and is not claimed to be the authors’ historical snapshot.
- Exact-province selection yields 23,862 local source records, while the paper reports 24,037 affected persons. These units are not directly comparable.
- The frozen independent mining population contains 10,656 transactions. The independent baseline completed 240/240 threshold-grid cells. At support 0.01 and confidence 0.4, the local unresampled aggregate was 57,769 raw, 48,458 lift-qualified, and 33,365 pruned rules.
- SMOTE-Tomek outputs contain fractional one-hot values and invalid factor cardinalities. They remain diagnostic-only and were not mined. Separate RandomOverSampler branches preserve valid observed categorical rows and completed 480/480 sensitivity-grid cells; ROS is not represented as the paper’s sampler.
- The paper’s author-exact counts/method are not reproduced. The local work is a fully documented independent reconstruction with explicit scope deviations.

### Historical Spark extension

- At `minSupport=0.01`, the three discovery folds produced 6,773 / 6,517 / 6,758 frequent itemsets and 1,422 / 1,352 / 1,364 severity-rule candidates for Bangkok / Chonburi / Nakhon Ratchasima holdouts.
- Main K=25 stability selection retained 21/25, 15/25, and 16/25 rules in the three held-out regions (equal-fold mean 0.6933). The confidence-filter/support comparator retained 15/25, 25/25, and 18/25 (mean 0.7733). These figures do not establish comparative superiority.
- The three folds are internal geographic holdouts on a finite dataset; all provinces had already appeared in Paper 1 exploratory work. They are not independent external validation folds.

### Registered sensitivity conclusions

Equal-fold mean retention for the stability method was: main K=25, 0.6933; `minSupport=0.005`, 0.6800; `minSupport=0.02`, 0.9467; K=50, 0.7800; λ=0, 0.6667; λ=1, 0.7333; stronger evidence floor, 0.8133; discovery-size-weighted mean, 0.7067. The confidence-filter/support comparator averaged 0.7733 in each K=25 branch. The higher observed means at some settings are descriptive sensitivity outcomes, not evidence of significance or superiority.

### Temporal validation

- Full-year 2025 Experiment A evaluated 5,178 eligible records. Its four primary methods retained, across three folds (75 slots each): confidence-filter/support 52/75; pooled confidence 35/75; pooled lift 38/75; stability 39/75.
- 2026 Experiment B evaluated 3,854 eligible YTD Jan–Oct records. Corresponding retentions were 59/75, 18/75, 29/75, and 22/75. The year remains a partial source snapshot; temporal precedence and prospective acquisition cannot be established from available metadata.
- Matched-window scoring used 4,282 eligible 2025 Jan–Oct and 3,854 eligible 2026 Jan–Oct transactions. The pooled STEP-11 historical reference used 9,058 transactions from 2020–2024 Jan–Oct; 1,598 of 10,656 region/year source rows were excluded from that matched historical reference for missing, non-Jan–Oct, or ambiguous month-token evidence.
- Matched 2025/2026 method retentions (75 selected rule slots per method): confidence-filter/support 55/75 vs 59/75; pooled confidence 30/75 vs 18/75; pooled lift 35/75 vs 29/75; stability 32/75 vs 22/75.

#### Matched spatial × temporal quadrants

| Classification | Fold-rule records |
|---|---:|
| Regionally stable + temporally stable | 47 |
| Regionally stable + temporally unstable | 5 |
| Regionally unstable + temporally stable | 36 |
| Regionally unstable + temporally unstable | 36 |
| Insufficient evidence | 66 |
| **Total** | **190** |

Across the 190 fold-rule records, 83 are temporally stable, 41 temporally unstable, and 66 insufficient. Of the 41 unstable rules, 40 have lift at or below one in at least one period and one also exceeds the confidence-range tolerance. Of the 66 insufficient cases, 61 fall below an evidence floor and five have an undefined metric. No significance test was performed.

## Negative, null, and unresolved findings

- The original paper’s printed rule totals conflict (12,030 in the guide versus Results-cell sum 12,531; a derived alternative is 12,532) and Bangkok MAJOR is reported as both 341 and 342. These discrepancies remain open; no target was chosen to force local agreement.
- Local category tokens cannot be mapped completely to the author’s groupings; Table I unit differences and the reported 132 encoded attributes remain unresolved. U01–U19 retain their evidence-ledger states.
- The paper’s SMOTE-Tomek categorical-validity failure blocks author-style synthetic mining. ROS and parser-recovery branches are explicitly independent sensitivities.
- No causal effect, statistical significance, general superiority, external validity, or operational deployment readiness is claimed.
- The related-work review is a targeted screen, not a systematic literature review; no “first-ever” or priority claim is supported.
- `ACC_CODE` is absent from 2026. Cross-year event leakage cannot be ruled out for that file. The 2026 source acquisition/cutoff dates remain unknown.
- The extension reused a shared STEP-11 semantic category representation. `RELATED_WORK.md` records a remaining discovery-only fitting audit for any frequency-informed vocabulary/filtering; semantic codebook reuse must remain distinct from discovery-fitted decisions. This should be disclosed or resolved before external publication.

## Frozen contribution wording

Recommended thesis/report wording:

> This work evaluates cross-regional consistency/stability-aware association-rule selection with held-out regional and matched temporal validation using Spark FP-Growth on a fixed Thailand TRAMS dataset snapshot. It compares stability-based ranking with pooled association-metric baselines under equal rule budgets. The study is an empirical evaluation of selection criteria, not a new frequent-itemset mining algorithm. Results are descriptive across three internal regional folds and inherit the documented source, category, severity, and eligibility limitations.

Do not claim a new mining algorithm, first-ever method, author-exact reproduction, statistically significant improvement, or verified prospective 2026 validation.

## Reproducibility and technology use

- Existing environment verified during closeout: Python 3.12.3; OpenJDK 17.0.21.1; PySpark 4.3.0; Py4J 0.10.9.9; NumPy 2.2.6; pandas 2.2.3; scikit-learn 1.6.1; imbalanced-learn 0.14.0; mlxtend 0.23.4; Matplotlib 3.10.1.
- Python handles CSV adapters, rule scoring/selection, Apriori/CAR/pruning, comparisons, and plots. PySpark handles bounded Parquet ingestion/audits, Spark FP-Growth candidate mining, and matched historical month-token projection. Spark is not attributed to Paper 1.
- Historical source ID: `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45` (2019–2024). Separate temporal files 2025/2026 are pinned by `artifacts/manifests/temporal_sources_2025_2026_v1.json`; all eight current raw file fingerprints matched their respective manifests at closeout.
- Paper 1 final report bundle: `results/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/`; nine final SVG/PNG figure pairs are under the matching `visualizations/paper_reproduction/final_report/...-v3/` path.
- Extension sensitivity bundle: `stability_aware_extension/results/sensitivity/registered-sensitivities-v1/sensitivity-campaign-v1-c68682b184b2-inputs-d83adab938-code-cf12185cb7/`.
- Matched temporal run: `stability_aware_extension/results/temporal/matched_2025_2026/matched-temporal-v1-c68682b184b2-inputs-b73ba1e0fb-cfg-ddf7be74d8-code-5b57751d33/`.
- The Paper 1 editable report is `reports/BDA_Original_Paper_Reproduction_Complete_Report.docx`. Its package/content checks passed; visual pagination and page-by-page rendering remain for human review.

## Repository audit and administrative status

- Closeout checks: 156 tests passed; 14 existing Matplotlib/PyParsing deprecation warnings; all repository JSON files parsed; Python compile check passed; 33 extension run manifests were inspected and all 391 indexed output files matched size/SHA-256 references; the Paper 1 final v3 manifest’s 33 outputs matched; all eight raw source hashes matched; DOCX package checks and `git diff --check` passed.
- One failed FP-Growth pilot manifest and one incomplete early Paper 1 balanced-sensitivity manifest remain as retained historical evidence. Corrected complete runs exist; these records must not be treated as final results. No missing references were found in the completed extension manifests or final v3 report bundle.
- Superseded Paper 1 v1/v2 report bundles and owner-run failure attempts remain on disk by design. No output was deleted during closeout. Keep them for provenance or archive them separately under a future approved retention policy.
- Repository is on `master` at `a6067e8babe891684009a6309facf81faa961ec0`, with `origin/master` as the local tracking reference. The worktree has substantial uncommitted/untracked project changes. No commit, push, fetch, or remote mutation was performed; live GitHub HEAD is not established.
- Setup-era status notes were reconciled in `docs/PROGRESS.md`, `configs/environment.yaml`, `docs/TECHNOLOGY_USAGE.md`, and `docs/REPRODUCIBILITY_SUMMARY.md`. Dated step logs remain historical evidence. Current temporal handoffs were updated so they no longer present completed runs as awaiting execution.

## Academic writing readiness

The project is ready for thesis/report drafting using the verified independent reconstruction, sensitivity, regional-holdout, and matched-window results. Before external submission, the author should review the open U01–U19 issues, document the discovery-only vocabulary audit, avoid inferential language, inspect the DOCX visually in Word, and state the 2026 acquisition/cutoff limitation. The repository is not a clean archival release until the owner reviews the dirty worktree and decides whether to commit the source/documentation changes.
