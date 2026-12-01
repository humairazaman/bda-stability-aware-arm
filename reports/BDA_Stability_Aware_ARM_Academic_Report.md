# Stability-Aware Association-Rule Selection for Road-Accident Severity in Thailand

*Independent reconstruction, held-out regional evaluation, and matched temporal validation with Spark FP-Growth*

## Abstract

Association rules mined in one region may retain high confidence in another while losing their positive association with the outcome. This study independently reconstructed a published road-accident association-rule analysis and evaluated four rule selectors on a common discovery candidate pool. The six historical Thailand TRAMS files contained 149,906 parsed records, of which 10,656 met the frozen mining criteria in Bangkok, Chonburi, and Nakhon Ratchasima. The local SMOTE-Tomek diagnostic produced invalid categorical transactions, so independent Apriori results were based on observed transactions and separately labeled random oversampling sensitivities. In three leave-one-region-out folds, the main stability selector achieved a mean retention of 0.6933, compared with 0.6800 for pooled confidence and 0.7733 for the confidence-filter/support comparator. The fixed stability lists retained 39 of 75 selected slots in 2025 and 22 of 75 in the 2026 January–October snapshot. In the matched-window analysis, 47 of 190 distinct fold–rule records were stable on both the regional and temporal axes. Overall, 83 were temporally stable, 41 unstable, and 66 had insufficient evidence. The results describe transfer within the observed cohorts. Differences in data provenance and implementation prevent author-exact reproduction, and acquisition timing for the partial 2026 snapshot could not be independently verified.

## Keywords

Association rules, road-accident severity, FP-Growth, cross-regional stability, leave-one-region-out evaluation, temporal validation, Thailand TRAMS

## 1. Introduction

Road-accident association rules summarize combinations of recorded circumstances that co-occur with a severity label. A discovery ranking can favor rules that are strong in a pooled sample even when the association is uneven across the provinces that make up that sample. Such rules can be difficult to interpret when transferred between regions or applied to a later reporting period.

This study had two objectives. The first was to reconstruct the analysis of Kuptabut and Songleknok [1] using the available TRAMS records and to identify which published targets the local evidence could support. The second was to evaluate **cross-regional consistency/stability-aware association-rule selection with held-out regional and matched temporal validation using Spark FP-Growth**. The evaluation asks whether a discovery confidence penalty improves rule retention under an equal selected-rule budget, how the ranking behaves under registered parameter variants, and how locked rule lists perform on later records.

## 2. Background and Paper 1 Overview

Kuptabut and Songleknok [1] studied severity associations in Bangkok, Chonburi, and Nakhon Ratchasima using categorical preprocessing, one-hot encoding, SMOTE-Tomek, Apriori, class association rules (CARs), and redundancy pruning. Their study provides a methodological reference and published numerical targets. The local project treats the publication, its comparison ledger, and the independent implementation as distinct evidence sources.

Regional association mining and regional road-accident comparisons already appear in the literature [2, 3]. FP-Growth is an established frequent-pattern mining method [4]. Here, stability refers to consistency of conditional confidence across geographic discovery samples. It differs from the subsampling-based statistical procedure called stability selection [5]. The contribution is the empirical design and its documented comparisons across regional and later temporal cohorts. The related-work review was targeted, so priority claims lie outside its evidentiary scope.

## 3. Experimental Environment and Dataset

The recorded environment was Ubuntu 24.04.2 under WSL2 on an Intel Core i5-1235U laptop with 7.73 GB physical RAM and about 5.8 GiB visible to WSL. The closeout recorded Python 3.12.3, OpenJDK 17.0.21.1, and PySpark 4.3.0. The main Spark runs used two local workers, a 2 GiB driver heap, and four shuffle partitions. These are local execution conditions.

Table 1 distinguishes annual source-row totals from analysis eligibility. The 2019 file used a materially different schema and contained 21,052 all-fields-empty rows, retained in the canonical source representation. Repeated 2023 event identifiers were also retained because their meaning could not be established from the IDs alone. Each later temporal CSV has separate source provenance. Row counts by filename year do not establish occurrence-date coverage.

**Table 1. Annual parsed source rows and snapshot scope.**

| Filename year | Parsed rows | Historical columns | Analysis scope |
| --- | --- | --- | --- |
| 2019 | 40,246 | 19 | Historical intake |
| 2020 | 21,239 | 38 | Historical intake |
| 2021 | 20,062 | 38 | Historical intake |
| 2022 | 20,566 | 38 | Historical intake |
| 2023 | 23,841 | 38 | Historical intake |
| 2024 | 23,952 | 38 | Historical intake |
| 2019–2024 total | 149,906 | — | Historical intake |
| 2025 | 23,715 | — | Full-year snapshot |
| 2026 | 18,448 | — | Jan–Oct snapshot |

*The temporal source schemas are recorded in their year-specific audits. Source: [annual_source_profile.csv](../results/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/annual_source_profile.csv), [2025 schema audit](../stability_aware_extension/results/temporal/2025/temporal-2025-v1-b163fa91170f-cfg-c657ad93ba-code-82862e59f4/schema_coverage_audit.json), [2026 schema audit](../stability_aware_extension/results/temporal/2026/temporal-2026-v1-42cdd12055c5-cfg-f2072e01b0-code-0a26112d02/schema_coverage_audit.json).*

## 4. Paper 1 Independent Reproduction

### 4.1 Original methodology and reconstruction protocol

Paper 1 reported 129,033 national source records, 37 source attributes, and 132 encoded attributes. Its Table II lists eight predictor factors plus severity despite a separate statement that ten attributes were retained. The predictor factors cover time, month, road, vehicle, location, collision characteristics, cause, and weather. Several grouping memberships and exact author settings were unavailable. Paper 1 also printed a record-set union in its support equation, although the surrounding verbal definition is consistent with joint occurrence. The reconstruction explicitly adopted joint occurrence for support and used the same joint count for confidence and lift.

The source-preserving canonical layer retained all 149,906 local parsed records. Exact province names yielded 23,862 target-province records, of which 20,632 received a severity label under the independent event-record semantics. The final mining population contained 10,656 eligible records. It excluded 9,357 at the frozen month parser, 619 for missing vehicle category, and 3,230 pre-2020 records at the schema and severity gate. Missing injury subtypes were not treated as zero. The independent encoding used 185 predictor dimensions. The date-recovery sensitivity admitted 8,928 rows with uniquely interpretable month-first dates that also met the other requirements, while keeping the baseline fixed.

### 4.2 Apriori, SMOTE-Tomek validity, and pruning

The local SMOTE-Tomek diagnostic produced fractional entries and invalid category blocks. Figure 1 shows why the resulting arrays were unsuitable for binary categorical transaction mining. The project preserved the arrays as diagnostic evidence and used original unresampled transactions for its primary branch. The two categorical-valid balancing sensitivities used RandomOverSampler to duplicate complete observed rows, independently by province.

![Fractional one-hot cells and affected rows after the local SMOTE-Tomek diagnostic, by province. The affected rows were excluded from categorical mining.](../visualizations/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/smote_categorical_validity.png)

**Figure 1. Fractional one-hot cells and affected rows after the local SMOTE-Tomek diagnostic, by province. The affected rows were excluded from categorical mining.**

*Source: [smote_categorical_validity.png](../visualizations/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/smote_categorical_validity.png).*

The valid Apriori branch used Python and mlxtend with minimum support 0.01 and unrestricted itemset length. It evaluated both compound-consequent and severity-only CAR policies. The primary rule grid used inclusive support and confidence boundaries, lift strictly above one, and independent F09 pruning. Under F09 a rule with the same antecedent and a strict consequent superset may dominate only if its confidence and lift are no lower. The unresampled grid completed 240 of 240 cells. The two oversampling grids completed 480 of 480 cells.

### 4.3 Reproduced results and comparison with published targets

The local national count exceeded the paper's reported source count by 20,873. The paper's provincial Table I total of 24,037 counts affected persons, while the 23,862 local selected observations are source records. The class semantics, snapshot, and analysis unit preclude direct equality comparisons. The local RandomOverSampler outputs also differ in method and unit from the paper's Table III values.

Table 2 compares the default threshold rule counts. Local pruned counts range from 8,084 to 33,365 across valid branches. The nine published Results cells sum to 12,531. Substituting the Conclusion's Bangkok major count of 342 for the Results value of 341 yields 12,532. The guide's separate 12,030 aggregate fails to match the published cell sum. For Chonburi fatal rules, the local unresampled grid yielded zero throughout the Figure 4 comparison, while the paper printed positive counts. Figure 2 places the numeric discrepancy in view without equating the populations. The published Table V–VII example rules lack a complete author token crosswalk. The reconstruction is independently verified for its documented scope, and author-exact reproduction remains blocked.

**Table 2. Rule counts at support 0.01 and confidence 0.40.**

| Population or reference | Raw | After lift | Pruned |
| --- | --- | --- | --- |
| Local unresampled | 57,769 | 48,458 | 33,365 |
| Frozen eligibility ROS | 18,432 | 18,432 | 9,765 |
| Month-recovery ROS | 12,487 | 12,487 | 8,084 |
| Paper 1 Results | 16,497 | Unavailable | 12,531 |

*Published cells are a numeric reference across different populations and methods. Source: [published_rule_count_comparison.csv](../results/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/published_rule_count_comparison.csv) and [ros_rule_count_comparison.csv](../results/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/ros_rule_count_comparison.csv).*

![Published Figure 4 rule counts and local unresampled counts across the Chonburi fatal threshold grid. The populations differ in sampling and measurement.](../visualizations/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/figure4_published_vs_local_numeric.png)

**Figure 2. Published Figure 4 rule counts and local unresampled counts across the Chonburi fatal threshold grid. The populations differ in sampling and measurement.**

*Source: [figure4_published_vs_local_numeric.png](../visualizations/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/figure4_published_vs_local_numeric.png).*

## 5. Proposed Stability-Aware Extension

### 5.1 Spark FP-Growth and regional design

The extension reused the 10,656 unresampled STEP-11 transactions: 5,112 from Bangkok, 3,140 from Chonburi, and 2,404 from Nakhon Ratchasima. Each fold used two provinces for discovery and the third for evaluation. Spark FP-Growth mined the pooled discovery transactions at minimum support 0.01 for the primary experiment. Candidate rules used a sorted predictor antecedent and one severity token on the consequent. The rule identity and discovery membership were recorded before accessing the held-out metrics.

For a rule X → Y in a sample of size N, let a be the antecedent count, y the consequent count, and j their joint count. The evaluation used support = j/N, confidence = j/a, and lift = jN/(ay), with undefined ratios reported when their denominators were zero. The common discovery pool required both contributing regions to have a ≥ 20, j ≥ 5, support ≥ 0.002, and lift > 1. Candidate rules were measured separately in both discovery provinces.

### 5.2 Stability score, baselines, and frozen selection

The stability score is the equal-region mean discovery confidence minus λ times the discovery confidence range. The primary penalty was λ = 0.5. With two discovery regions this score equals the smaller of their two confidences. Under ties, the stability selector uses minimum regional lift, pooled support, and canonical rule identity. Comparator selectors rank by pooled confidence, pooled lift, or pooled support after requiring pooled confidence ≥ 0.4. Pooled association metrics use summed counts before computing ratios. All four methods used the same candidate eligibility pool and a primary budget of 25 selected slots per fold.

The lock recorded the rule membership and discovery configuration. The subsequent evaluation computed metrics on only the held-out province for that fold. A rule was retained if it met the evidence floors and had lift > 1 on that province. The denominator remained the locked slot count, including any unevaluable rules. The temporal analyses use the same frozen main selections and evidence policy. Retention assesses whether a selected association survives the stated evidence gates. It is distinct from classification accuracy or an emergency response forecast.

## 6. Regional Validation Results

The Bangkok, Chonburi, and Nakhon Ratchasima holdouts yielded 6,773, 6,517, and 6,758 discovery itemsets, respectively. The corresponding severity-rule candidate counts were 1,422, 1,352, and 1,364 before the common-pool evidence gates.

Table 3 shows that the stability selector matched pooled confidence in two folds and retained one additional rule in Nakhon Ratchasima. Its equal-fold retention mean was 0.6933, against 0.6800 for pooled confidence. The confidence-filter/support comparator achieved the highest mean of the four methods at 0.7733, despite retaining fewer rules than stability in Bangkok. The observed stability advantage over pooled confidence is one of 75 selected slots across the three folds. The confidence-filter/support advantage in the average is six slots relative to stability. The small and overlapping internal fold design supports a descriptive interpretation.

**Table 3. Historical held-out retention at K = 25.**

| Method | Bangkok | Chonburi | Nakhon Ratchasima | Total | Fold mean |
| --- | --- | --- | --- | --- | --- |
| Stability | 21/25 | 15/25 | 16/25 | 52/75 | 0.6933 |
| Pooled confidence | 21/25 | 15/25 | 15/25 | 51/75 | 0.6800 |
| Pooled lift | 13/25 | 18/25 | 15/25 | 46/75 | 0.6133 |
| Confidence filter / support | 15/25 | 25/25 | 18/25 | 58/75 | 0.7733 |

*Each column gives retained selected slots in the named holdout. Source: [selection_evaluation.csv](../stability_aware_extension/results/evaluation/evaluation-locked-holdout-evaluation-v1-c68682b184b2-cfg-52402b3dc3-code-eae0eda74e/selection_evaluation.csv).*

## 7. Registered Sensitivity Analysis

The sensitivity campaign included both alternative mining-support thresholds, the K = 50 budget, λ = 0 and λ = 1, a stronger evidence floor, and discovery-size weighting of mean confidence with the primary range penalty. The stronger floor required at least 40 antecedent records, 10 joint records, and support of 0.004. Table 4 and Figure 3 summarize the retained fractions. Changing mining support changes the candidate universe. K = 50 changes the number of selected slots. The other variants alter the discovery rule ranking or its eligibility pool.

**Table 4. Registered sensitivity means across three folds.**

| Discovery variant | Stability | Pooled confidence | Pooled lift | Confidence filter / support |
| --- | --- | --- | --- | --- |
| Main (λ = 0.5, K = 25) | 0.6933 | 0.6800 | 0.6133 | 0.7733 |
| Mining support 0.005 | 0.6800 | 0.6533 | 0.8133 | 0.7733 |
| Mining support 0.02 | 0.9467 | 0.8933 | 0.8400 | 0.7733 |
| K = 50 | 0.7800 | 0.7333 | 0.7000 | 0.8133 |
| λ = 0 | 0.6667 | 0.6800 | 0.6133 | 0.7733 |
| λ = 1 | 0.7333 | 0.6800 | 0.6133 | 0.7733 |
| Stronger evidence floor | 0.8133 | 0.8000 | 0.5867 | 0.7733 |
| Discovery-size weighted mean | 0.7067 | 0.6800 | 0.6133 | 0.7733 |

*Each cell is an equal-fold mean for the given configuration. Source: [mean_retention_by_variant_method.csv](../stability_aware_extension/results/sensitivity/registered-sensitivities-v1/sensitivity-campaign-v1-c68682b184b2-inputs-d83adab938-code-cf12185cb7/tables/mean_retention_by_variant_method.csv).*

The highest observed stability mean was 0.9467 at discovery support 0.02. This condition also produced a smaller candidate universe. Under discovery-size weighting the mean moved from 0.6933 to 0.7067, with the additional retained slot in Nakhon Ratchasima. The sensitivity branches are secondary to the opened main holdouts. They characterize the dependence on design choices and do not designate a new primary configuration.

![Equal-fold mean held-out retention across the main protocol and seven registered sensitivity branches. The plotted differences are descriptive.](../stability_aware_extension/results/sensitivity/registered-sensitivities-v1/sensitivity-campaign-v1-c68682b184b2-inputs-d83adab938-code-cf12185cb7/figures/retention_by_variant_method.png)

**Figure 3. Equal-fold mean held-out retention across the main protocol and seven registered sensitivity branches. The plotted differences are descriptive.**

*Source: [retention_by_variant_method.png](../stability_aware_extension/results/sensitivity/registered-sensitivities-v1/sensitivity-campaign-v1-c68682b184b2-inputs-d83adab938-code-cf12185cb7/figures/retention_by_variant_method.png).*

## 8. 2025 Temporal Validation

Experiment A applied the frozen historical rule lists to the observed January–December 2025 snapshot. The audited source used Excel serial occurrence dates, which were converted using a separate adapter. Of 23,715 parsed records, 5,178 were eligible across the three evaluated provinces: 2,544 Bangkok, 1,513 Chonburi, and 1,121 Nakhon Ratchasima. The 2025 audit found no exact historical ACC_CODE matches. Exact-code checks cannot establish that distinct identifiers always refer to distinct events.

Table 5 and Figure 4 summarize retention by fold and method. Stability retained 39/75 slots in 2025 versus 52/75 in the historical regional evaluation. Confidence-filter/support retained 52/75 versus 58/75, and pooled confidence retained 35/75 versus 51/75. This comparison includes the full observed 2025 calendar period.

**Table 5. Frozen-rule retention in the 2025 full-year snapshot.**

| Method | Bangkok | Chonburi | Nakhon Ratchasima | Total | Historical total |
| --- | --- | --- | --- | --- | --- |
| Stability | 12/25 | 14/25 | 13/25 | 39/75 | 52/75 |
| Pooled confidence | 12/25 | 12/25 | 11/25 | 35/75 | 51/75 |
| Pooled lift | 13/25 | 14/25 | 11/25 | 38/75 | 46/75 |
| Confidence filter / support | 15/25 | 25/25 | 12/25 | 52/75 | 58/75 |

*Source: [method_summary_2025.csv](../stability_aware_extension/results/temporal/2025/temporal-2025-v1-b163fa91170f-cfg-c657ad93ba-code-82862e59f4/method_summary_2025.csv).*

![Historical and full-year 2025 retention for locked methods across three provinces. Each primary fold–method comparison uses 25 selected slots.](../stability_aware_extension/results/temporal/2025/temporal-2025-v1-b163fa91170f-cfg-c657ad93ba-code-82862e59f4/historical_vs_2025_retention.png)

**Figure 4. Historical and full-year 2025 retention for locked methods across three provinces. Each primary fold–method comparison uses 25 selected slots.**

*Source: [historical_vs_2025_retention.png](../stability_aware_extension/results/temporal/2025/temporal-2025-v1-b163fa91170f-cfg-c657ad93ba-code-82862e59f4/historical_vs_2025_retention.png).*

## 9. 2026 YTD Validation

Experiment B applied the same locked rules and qualification thresholds to the observed January 1–October 31, 2026 cohort. It is designated **PARTIAL_YTD_JAN_OCT_2026**. Of 18,448 parsed source rows, 3,854 were eligible in the three provinces: 1,915 Bangkok, 1,078 Chonburi, and 861 Nakhon Ratchasima. The source lacks ACC_CODE, so exact historical event-ID overlap is untestable. Unknown acquisition and cutoff metadata leave prospective timing independently unverified.

Table 6 and Figure 5 show that confidence-filter/support retained 59/75 selected slots, compared with 22/75 for stability, 18/75 for pooled confidence, and 29/75 for pooled lift. The apparent contrast with the corresponding full-year 2025 counts mixes unequal calendar windows. Section 10 supplies the seasonally aligned comparison.

**Table 6. Frozen-rule retention in the 2026 Jan–Oct snapshot.**

| Method | Bangkok | Chonburi | Nakhon Ratchasima | Total | Historical total |
| --- | --- | --- | --- | --- | --- |
| Stability | 3/25 | 6/25 | 13/25 | 22/75 | 52/75 |
| Pooled confidence | 3/25 | 5/25 | 10/25 | 18/75 | 51/75 |
| Pooled lift | 12/25 | 7/25 | 10/25 | 29/75 | 46/75 |
| Confidence filter / support | 22/25 | 20/25 | 17/25 | 59/75 | 58/75 |

*Source: [method_summary_2026.csv](../stability_aware_extension/results/temporal/2026/temporal-2026-v1-42cdd12055c5-cfg-f2072e01b0-code-0a26112d02/method_summary_2026.csv).*

![Historical and 2026 January–October retention for unchanged locked methods. The 2026 evaluation uses the available partial-year snapshot.](../stability_aware_extension/results/temporal/2026/temporal-2026-v1-42cdd12055c5-cfg-f2072e01b0-code-0a26112d02/historical_vs_2026_retention.png)

**Figure 5. Historical and 2026 January–October retention for unchanged locked methods. The 2026 evaluation uses the available partial-year snapshot.**

*Source: [historical_vs_2026_retention.png](../stability_aware_extension/results/temporal/2026/temporal-2026-v1-42cdd12055c5-cfg-f2072e01b0-code-0a26112d02/historical_vs_2026_retention.png).*

## 10. Matched 2025 Jan–Oct vs 2026 Jan–Oct Temporal Validation

The matched run filtered the 2025 and 2026 eligible cohorts to January 1 through October 31 in each year. It retained 4,282 2025 and 3,854 2026 records. The temporal classification also used a historical January–October reference pooled over 2020–2024 within each province. That reference contributed 9,058 historical eligible transactions. The other 1,598 historical eligible transactions were outside the month window or lacked a unique qualifying month token. Historical calendar membership used the frozen transaction month tokens, whereas both later cohorts used audited occurrence dates.

Table 7 reports a matched decline from 32/75 to 22/75 stability slots and from 30/75 to 18/75 pooled-confidence slots. Pooled lift declined from 35/75 to 29/75. Confidence-filter/support increased from 55/75 to 59/75. Figure 6 shows the aggregate pattern. Fold-level results in the matched method summary show that, for example, stability declined from 10/25 to 3/25 in Bangkok but increased from 11/25 to 13/25 in Nakhon Ratchasima. Aligning calendar windows reduces one comparability problem. Changes in annual reporting, eligibility or cohort composition remain possible explanations.

**Table 7. Retention across the January–October matched cohorts.**

| Method | Historical Jan–Oct | 2025 Jan–Oct | 2026 Jan–Oct | 2026 − 2025 |
| --- | --- | --- | --- | --- |
| Stability | 51/75 | 32/75 | 22/75 | -10 slots |
| Pooled confidence | 49/75 | 30/75 | 18/75 | -12 slots |
| Pooled lift | 44/75 | 35/75 | 29/75 | -6 slots |
| Confidence filter / support | 59/75 | 55/75 | 59/75 | +4 slots |

*The historical column uses the 2020–2024 matched reference, with 75 slots per method. Source: [matched_method_summary.csv](../stability_aware_extension/results/temporal/matched_2025_2026/matched-temporal-v1-c68682b184b2-inputs-b73ba1e0fb-cfg-ddf7be74d8-code-5b57751d33/matched_method_summary.csv).*

![Aggregate retention by frozen selection method for 2025 and 2026 under matched January–October windows.](../stability_aware_extension/results/temporal/matched_2025_2026/matched-temporal-v1-c68682b184b2-inputs-b73ba1e0fb-cfg-ddf7be74d8-code-5b57751d33/matched_method_retention.png)

**Figure 6. Aggregate retention by frozen selection method for 2025 and 2026 under matched January–October windows.**

*Source: [matched_method_retention.png](../stability_aware_extension/results/temporal/matched_2025_2026/matched-temporal-v1-c68682b184b2-inputs-b73ba1e0fb-cfg-ddf7be74d8-code-5b57751d33/matched_method_retention.png).*

## 11. Spatial × Temporal Stability Analysis

The initial spatial × temporal analysis assigned no temporal quadrants because the full-year 2025 and partial-year 2026 windows differed. The subsequent matched analysis used the previously measured spatial states and three temporally aligned periods: the historical 2020–2024 pooled reference and the two later January–October cohorts. Each axis required sufficient per-sample evidence and defined metrics. A stable state required confidence range ≤ 0.10 and lift > 1 in every sample on that axis. Samples below the evidence floors or with undefined metrics entered the insufficient-evidence state. A rule with sufficient evidence but falling outside the stability criterion entered the unstable state.

The classification unit is a distinct fold–rule record. Sharing a rule between selectors in a fold does not add a new record. Table 8 and Figure 7 show the 190-record partition. Of the 41 temporally unstable records, all 41 had lift ≤ 1 in at least one period, including one that also exceeded the confidence-range tolerance. Of the 66 temporal insufficient-evidence records, 61 fell below an evidence floor and five had undefined metrics. Forty of those 66 were regionally stable. This distinction matters because a rule may have adequate evidence and a consistent association over regions yet lack enough observations to assess its later stability.

**Table 8. Spatial × temporal classification of the 190 distinct fold–rule records.**

| Regional state | Temporal stable | Temporal unstable | Temporal insufficient | Total |
| --- | --- | --- | --- | --- |
| Stable | 47 | 5 | 40 | 92 |
| Unstable | 36 | 36 | 13 | 85 |
| Insufficient evidence | 0 | 0 | 13 | 13 |
| All regional states | 83 | 41 | 66 | 190 |

*The four jointly classifiable cells contain 124 records. The separate insufficient-evidence category contains 66. Source: [spatial_temporal_classifications.csv](../stability_aware_extension/results/temporal/matched_2025_2026/matched-temporal-v1-c68682b184b2-inputs-b73ba1e0fb-cfg-ddf7be74d8-code-5b57751d33/spatial_temporal_classifications.csv).*

![Joint regional and matched temporal stability for 190 fold–rule records. Insufficient-evidence records are shown separately from the four quadrants.](../stability_aware_extension/results/temporal/matched_2025_2026/matched-temporal-v1-c68682b184b2-inputs-b73ba1e0fb-cfg-ddf7be74d8-code-5b57751d33/matched_spatial_temporal_quadrants.png)

**Figure 7. Joint regional and matched temporal stability for 190 fold–rule records. Insufficient-evidence records are shown separately from the four quadrants.**

*Source: [matched_spatial_temporal_quadrants.png](../stability_aware_extension/results/temporal/matched_2025_2026/matched-temporal-v1-c68682b184b2-inputs-b73ba1e0fb-cfg-ddf7be74d8-code-5b57751d33/matched_spatial_temporal_quadrants.png).*

## 12. Discussion

The historical test provides modest descriptive support for the stability score relative to pooled confidence. The confidence-filter/support comparator achieved higher mean retention than stability on the historical main design and retained more slots in each later aggregate. A plausible interpretation is that the confidence filter followed by support ranking favors commonly observed patterns that meet the later evidence floors. This mechanism was not isolated experimentally and may vary by severity, region, and year.

The sensitivity campaign shows that the apparent ordering depends on specification. In particular, greater retention under higher discovery support applies to a changed candidate pool. The matched-window analysis adds a separate observation: 36 rules were temporally stable despite regional instability, while five showed the opposite pattern with sufficient evidence on both axes. A single regional consistency score cannot substitute for later evaluation. Preserving the insufficient-evidence category prevents sparse observations from being interpreted as demonstrated instability.

## 13. Threats to Validity and Limitations

**Construct validity.** TRAMS observations are subject to local reporting and coding practices. Event-record severity and published affected-person counts have different units. Source-vintage identity, category mappings, the original one-hot vocabulary, sampler details, rule semantics, and pruning settings remain unresolved under U01–U19. Duplicate source IDs also do not uniquely resolve event identity.

**Internal validity.** The three provinces had already appeared in Paper 1 exploration, and discovery folds overlap. The extension used a shared STEP-11 semantic codebook. Any frequency-informed vocabulary decisions require a discovery-only fitting audit before making stronger leakage-control claims. Registered secondary variants were evaluated after the main holdouts were opened, so improved descriptive results cannot be treated as fresh confirmation.

**Temporal and external validity.** Matched months improve calendar alignment without removing changes in reporting, eligibility, or class prevalence. The full-year 2025 window and the 2026 YTD window must be distinguished in unmatched comparisons. Missing 2026 acquisition and cutoff metadata prevent confirmation of prospective ordering and missing ACC_CODE limits overlap checks. Three internal regional folds do not support population-wide inference, causal conclusions, or operational prediction claims.

## 14. Reproducibility and Technology Stack

The data lineage starts with separate SHA-256 manifests for the six historical sources and two temporal sources. Run manifests pin the source, configuration, code, and output fingerprints. The Paper 1 v3 bundle contains the annual profile, eligibility accounting, categorical-validity diagnostics, threshold tables, and publication comparison ledger. Extension manifests record the main regional selection lock and its evaluation, the registered campaign, and the temporal outputs. The manuscript's tables were transcribed or aggregated from these fixed artifacts. The source index below identifies the underlying files and bundles.

Python handles Apriori/CAR mining, pruning, adapters, ranking, temporal rule metrics, descriptive aggregation, testing, and reporting. PySpark handles Parquet processing, discovery FP-Growth, regional rule counts, and projection of the historical matched-month reference. The main environment included Py4J 0.10.9.9, NumPy 2.2.6, pandas 2.2.3, scikit-learn 1.6.1, imbalanced-learn 0.14.0, mlxtend 0.23.4, and Matplotlib 3.10.1. Spark is part of the local workflow and the extension. The original paper is cited separately for its reported methodology.

The final project closeout recorded 156 passing tests, eight matching source fingerprints, 33 matching Paper 1 v3 output entries, and 391 matching extension output entries across 33 manifests. One manifest documents a failed early pilot. The successful corrected runs and the earlier failure are separately recorded. The bounded repeatability audit matched the logical itemset and candidate hashes for the Bangkok fold. The repository's append-only extension progress document preserves run and verification history.

**Repository evidence index**

- [Paper 1 v3 tables and figures](../results/paper_reproduction/final_report/c68682b184b2-7fae795de76c-2b9cf960b11b-v3/final_report_manifest.json)
- [Historical selected-rule lock](../stability_aware_extension/results/selection/selection-discovery-selection-v1-c68682b184b2-cfg-8f3cbda0db-code-09bab3e1e2/selection_lock.json)
- [Historical held-out evaluation manifest](../stability_aware_extension/results/evaluation/evaluation-locked-holdout-evaluation-v1-c68682b184b2-cfg-52402b3dc3-code-eae0eda74e/run_manifest.json)
- [Registered sensitivity manifest](../stability_aware_extension/results/sensitivity/registered-sensitivities-v1/sensitivity-campaign-v1-c68682b184b2-inputs-d83adab938-code-cf12185cb7/run_manifest.json)
- [2025 validation manifest](../stability_aware_extension/results/temporal/2025/temporal-2025-v1-b163fa91170f-cfg-c657ad93ba-code-82862e59f4/run_manifest.json)
- [2026 YTD validation manifest](../stability_aware_extension/results/temporal/2026/temporal-2026-v1-42cdd12055c5-cfg-f2072e01b0-code-0a26112d02/run_manifest.json)
- [Initial spatial × temporal manifest](../stability_aware_extension/results/temporal/spatial_temporal/spatial-temporal-v1-c68682b184b2-inputs-2b34b5e152-cfg-56f9d190bf-code-cdcf2207ad/run_manifest.json)
- [Matched temporal manifest](../stability_aware_extension/results/temporal/matched_2025_2026/matched-temporal-v1-c68682b184b2-inputs-b73ba1e0fb-cfg-ddf7be74d8-code-5b57751d33/run_manifest.json)
- [Master extension progress](../stability_aware_extension/EXTENSION_MASTER_PROGRESS.docx)
- [Closeout and known limitations](../docs/FINAL_PROJECT_CLOSEOUT.md)

## 15. Conclusion and Future Work

The independent reconstruction produced auditable rule counts while exposing data and methods that prevent author-exact reproduction. The Spark extension evaluated a cross-regional consistency penalty under frozen rule budgets and documented its sensitivity to discovery thresholds and qualification settings. The main stability method slightly exceeded pooled confidence on historical mean retention, while the confidence-filter/support comparator retained the most slots overall in the historical and later comparisons. The matched analysis classified 83 records as temporally stable, 41 as unstable, and 66 as insufficient, of which 47 stable records also met the regional stability criterion.

Future work can strengthen the design with externally sampled provinces, a predeclared vocabulary-fitting protocol, timestamped temporal acquisition, stronger event-identity provenance, and comparisons across more matched periods. Access to the original category mappings and sampling configuration would support a more faithful reconstruction. The results here support a reproducible local evaluation of rule selection under regional and temporal variation.

## 16. References

[1] Kuptabut, S., & Songleknok, S. (2025). Association rule mining of road traffic accidents in Thailand. *Engineering, Technology & Applied Science Research, 15*(6), 28613–28621. https://doi.org/10.48084/etasr.12933

[2] Ding, W., Eick, C. F., Yuan, X., Wang, J., & Nicot, J.-P. (2011). A framework for regional association rule mining and scoping in spatial datasets. *GeoInformatica, 15*(1), 1–28. https://doi.org/10.1007/s10707-010-0111-6

[3] Chai, A. B. Z., Lau, B. T., Tee, M. K. T., & McCarthy, C. (2023). Comparative analysis of regional variations in road traffic accident patterns with association rule mining. *EAI Endorsed Transactions on Pervasive Health and Technology, 9*. https://doi.org/10.4108/eetpht.9.3173

[4] Han, J., Pei, J., & Yin, Y. (2000). Mining frequent patterns without candidate generation. *Proceedings of the ACM SIGMOD International Conference on Management of Data*. https://doi.org/10.1145/342009.335372

[5] Meinshausen, N., & Bühlmann, P. (2010). Stability selection. *Journal of the Royal Statistical Society: Series B (Statistical Methodology), 72*(4), 417–473. https://doi.org/10.1111/j.1467-9868.2010.00740.x
