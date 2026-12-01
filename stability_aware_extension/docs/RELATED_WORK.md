# S32 — Related-Work and Novelty Verification

**Review date:** 25 November 2026 (Asia/Karachi)
**Operational step:** BDA-EXT-STEP-03
**Master Guide step:** S32 — Validate research gap and extension requirements
**Status:** COMPLETED as a bounded, targeted literature screen; **no priority or first-ever novelty claim is established**.
**Scope:** Desk review only. No source data, code, Spark job, or experiment was run.

## 1. Decision summary

The proposed extension cannot claim novelty for (a) applying FP-Growth to road-traffic-accident (RTA) data, (b) comparing RTA association patterns across regions, (c) severity-stratified association-rule analysis, or (d) the general idea that rules can be assessed for stability. Prior work covers each of these elements, including a close 2023 RTA study that uses FP-Growth and compares severity-specific patterns in six regional/national datasets.

The defensible, narrow contribution candidate is an **empirical evaluation protocol**: on one shared Thai TRAMS source with a common categorical vocabulary, mine severity class-association-rule candidates only from two discovery provinces, compute the same rules' metrics on unresampled observations in each discovery province, compare a predeclared between-province consistency ranking with pooled-confidence and pooled-lift rankings at matched rule budgets, lock selections, and evaluate their retention on the third province. This is a synthesis and domain-specific evaluation design, not a newly invented FP-Growth or association-rule algorithm. The proposed score and protocol still require execution and evidence; this review does not establish that they are novel in the entire literature.

The targeted search did not identify an exact match for that complete design in the sources inspected. That statement is a bounded search observation, **not evidence that no such work exists**. No “first,” “first-ever,” or algorithmic-novelty claim is authorized. Any thesis or publication should describe this as a focused empirical case study unless a broader database search substantiates a stronger claim.

## 2. Review method and limits

Search date: 25 November 2026. Search access was through general scholarly web indexing and primary publisher/repository pages. Queries included:

- `association rule mining cross regional stability rules geographic transferability stability association rule mining`
- `association rule mining stable rules across datasets stability measures regional association mining paper`
- `traffic accident association rule mining multiple regions severity cross-region comparison paper`
- `association rule mining cross validation geographic regions rule selection confidence stability holdout regions`
- `regional association rules road traffic accident FP-Growth across regions severity`
- `association rule cross-region stability rules mining`
- `association rules robustness stability geographic regions mining`

Inclusion prioritized primary research directly relevant to regional association rules, cross-region RTA patterns, stability/reproducibility of association rules, or parameter-dependent rule-set stability. Source identity and relevant method claims were checked against accessible article pages or article text. The screen was not a systematic review: no reproducible Scopus, Web of Science, IEEE Xplore, or ACM Digital Library export was available; searches were not exhaustive; some publisher pages returned access errors; citation chaining and duplicate screening were not completed. Search terms and findings are retained here so a later broader review can extend rather than silently replace this record.

## 3. Evidence matrix

| Source | Population and method reported | Overlap with this extension | Important difference | Novelty implication |
|---|---|---|---|---|
| Chai et al. (2023), *Comparative analysis of regional variations in road traffic accident patterns with association rule mining* | Six open-access country/region RTA datasets; preprocessing followed by FP-Growth in Orange; rules analyzed separately by severity; support, confidence, lift filters; regional similarities and differences reported. | **Very high domain overlap:** regional RTA association analysis, FP-Growth, severity-stratified rules, and rule metrics already exist. | Separate public datasets and regional rule summaries; the reviewed method does not describe the proposed shared Thai-source candidate universe, two-region discovery / third-region locked holdout, or equal-budget stability-vs-confidence/lift selection comparison. | Rules out novelty claims for FP-Growth-on-RTA and regional RTA comparison. Supports narrowing to the transfer/retention evaluation protocol; exact absence remains unproven.
| Ding et al. (2011), *A framework for regional association rule mining and scoping in spatial datasets* | Spatial regional association mining; discovers interesting regions and scopes where rules are valid, using a reward-based region discovery/scoping framework and a Texas arsenic case study. | **High conceptual overlap:** association validity is evaluated across regions, and region-specific patterns are explicit. | Focus is spatial region discovery and rule scoping, not fixed administrative RTA provinces, severity CAR ranking at matched budgets, or a rotating held-out-province retention experiment. | Regional rule validity is established prior art; the extension must distinguish its fixed-region comparative evaluation from region discovery/scoping.
| Lin et al. (2013), *PARAS: A Parameter Space Framework for Online Association Mining* | Indexes rule sets over support/confidence query parameters; “stable regions” are areas in parameter space where a dataset's output rule set remains unchanged. | Uses the term “stable” for association-rule sets and studies rule-set invariance. | Stability refers to threshold/parameter-space invariance on a dataset, not repeatability across samples or transfer across geographic populations. | Use “cross-region rule consistency/stability” with an explicit definition; do not imply the proposed score is the same as PARAS stability.
| Meinshausen and Bühlmann (2010), *Stability selection* | A general subsampling-based structure/variable selection approach with finite-sample false-selection error control under stated assumptions. | Establishes formal stability-selection terminology and a perturb-and-aggregate selection framework. | It is not association-rule metric ranking across administrative regions; the extension's `mean − λ × range` score does not implement their procedure or inherit its error guarantees. | Do not call the extension's score “stability selection” or imply formal error control. Cite this work only to distinguish concepts.
| Du et al. (2024), *An Association Rule Mining-Based Modeling Framework for Characterizing Urban Road Traffic Accidents* | 4,285 Hubei urban accidents; clusters observations by conditions, applies ARM within clusters, and adds classification based on association rules for casualty outcomes. | RTA associations, outcome/severity analysis, context-specific rule comparisons. | One province with condition clusters rather than common rules transferred across administrative regions and held-out-region selection. | Supports contextual/grouped RTA ARM as established; not an exact match to the proposed evaluation design.
| Xiao et al. (2026), *Association rule mining identifies baseline clinical patterns associated with pulmonary infection...* | 1,243 hospital episodes; Apriori rules from a development cohort with multiple imputation; stability measured by recurrence across imputed datasets; subsequent temporal validation. | Direct evidence that association-rule stability/reproducibility and separate validation are active ideas; recent and methodologically relevant. | Clinical—not transport—domain; stability is recurrence across imputations, not confidence consistency across regions; temporal validation evaluates a downstream rule-derived model. | General stability of association rules is not novel. The proposed dimension is geographic/domain shift in fixed severity CARs; terminology and claim must remain scoped.

## 4. Closest overlap and distinction

Chai et al. is the closest domain precedent. It expressly set out to use FP-Growth to discover and compare RTA patterns across regions, analyzes rules by severity, and evaluates support, confidence, and lift. It also notes that regional patterns differ and that patterns may not distinguish severity consistently in some datasets. Therefore, the proposed work must not present those elements as new.

The prospective difference is not merely using Spark: Spark is an implementation platform, and the reviewed RTA FP-Growth work already establishes FP-Growth as an RTA mining option. The intended additional question is whether **ranking an identical set of source-derived severity rules by agreement of discovery-region confidence, under regional evidence and lift gates, yields a different retention profile in a third region than conventional pooled-metric rankings at the same selection budget**. This is an empirical comparative question. A result showing no improvement, unstable rankings, or infeasible matched budgets is scientifically valid and must be reported as such.

The planned score `S = mean(confidence_g) - 0.5 × range(confidence_g)` is an independently specified ranking policy, not an author-reported or literature-validated universal stability estimator. With exactly two discovery regions it reduces algebraically to the smaller of the two confidences. Its relevance therefore depends on the prespecified evidence/lift gates, matched candidate universe, and sensitivity analyses already recorded in `EXTENSION_METHOD_SPECIFICATION.md`. Do not label this score “stability selection” in the formal statistical sense.

## 5. Population, severity, and validation comparability

- The proposed extension reuses 10,656 unresampled STEP-11 item-array transactions from the three provinces, subject to the verified STEP-11 eligibility and exclusions. It does not reuse ROS or SMOTE-Tomek populations as regional prevalence.
- Master Guide S33–S34 audit output reviewed for the prior operational step reports Bangkok 5,112, Chonburi 3,140, and Nakhon Ratchasima 2,404 eligible rows. Class counts (FATAL/MAJOR/MINOR) are Bangkok 102/104/4,906; Chonburi 143/122/2,875; Nakhon Ratchasima 219/130/2,055. These are local source-record counts under independent preprocessing, not the paper's affected-person counts.
- Severity is the inherited independent STEP-11 source-record label. Cross-region class semantics and source reporting comparability remain conditional on the existing codebook/mapping and severity limitations. They are not author-exact labels established by the cross-region audit.
- The rotating three folds are internal geographic holdouts among three known provinces. All three provinces were previously used in Paper 1 reproduction/exploration; they are **not virgin external validation regions**. Report “held-out within this extension fold,” not “external validation” or generalizable transfer to Thailand.
- The S33–S34 audit verified source-row/event leakage and absence of regional identity tokens in predictor items, but it did not establish discovery-only fitting of frequency-derived vocabulary or candidate filters. The existing STEP-11 vocabulary/frequencies include all three provinces. S35 must separate a fixed semantic codebook (which may be shared if independent of regional frequencies) from any frequency-informed vocabulary, token eligibility, threshold or candidate decision; the latter must be fit on discovery regions only. This is a remaining implementation acceptance check, not a finding that the audit failed.
- Region-specific denominator sizes and class imbalance are unequal. Report region-level denominators, evidence coverage, class composition, and the small number of geographic units. Treat fold-level outcomes as descriptive; do not make population-wide or conventional significance claims from three overlapping folds.
- The input audit found 44 repeated event-ID groups and 47 excess rows within regions; none crossed regions. These rows are retained. Dependence within provinces remains a limitation for inferential uncertainty.

## 6. Frozen question and outcome interpretation

Subject to owner approval of the method protocol, the primary question is:

> Among severity CARs generated from the same discovery-only candidate universe, does the predeclared discovery-region confidence-consistency ranking retain a greater fraction of selected rules meeting the prespecified evidence and positive-lift criteria in the held-out province than pooled-confidence ranking at the same feasible rule budget?

The primary contrast remains stability ranking versus pooled-confidence ranking. Pooled-lift and Spark-style confidence/support filters are comparison baselines. Use the already recorded candidate policy, evidence floors, deterministic tie-breaks, locked selections, and `K_eff` definition. No thresholds or score weights were selected from the reviewed literature to optimize results. Report all registered sensitivity branches and infeasible fold/method cells.

Interpretation rules:

1. A higher holdout retention rate supports this exact finite-source comparison only, not causal inference, universal superiority, or external geographic validity.
2. Equal or lower retention is a negative finding and does not justify changing the score after seeing the holdout.
3. A difference in raw local support/confidence can reflect denominator, severity composition, coding, date/vehicle eligibility, or region effects; it is not by itself a causal regional effect.
4. The candidate universe must be identical across ranking methods within each fold and mined using discovery data only. The holdout cannot influence candidate generation, vocabulary, thresholds, ranking, tie-breaking, or budget.
5. The stability score and metrics are association summaries, not predictive probabilities calibrated for deployment.

## 7. Contribution wording approved by this review

**Permitted provisional wording:** “We evaluate a prespecified cross-region consistency ranking for Thai traffic-accident severity association rules by comparing locked equal-budget rule selections on a rotating held-out province, against pooled association-metric baselines.”

**Not supported:** “first regional RTA ARM study”; “first Spark FP-Growth road-safety method”; “first stable association-rule method”; “novel stability algorithm”; or claims of external validation, causal explanation, author-exact reproduction, or national representativeness.

This is a literature-screen decision, not an empirical result. If a formal novelty claim is required for publication, complete a systematic search in Scopus/Web of Science and IEEE/ACM or equivalent, with database-specific queries, date range, deduplication, inclusion/exclusion protocol, and citation chaining. Reassess the contribution if a paper is found that combines fixed geographic discovery/holdout, common severity-rule candidates, cross-region consistency ranking, and equal-budget validation.

## 8. Sequencing and gate result

The extension implementation plan specified S32 before S33–S34, but the owner and assistant completed the S33–S34 input/fold audit before this S32 literature review. That sequencing deviation is retained explicitly. No S35 mining has started. The successful S33–S34 audit and tests remain valid as input/fold evidence, but do not retroactively establish novelty.

**S32 result:** the bounded review is complete and narrows the contribution sufficiently to proceed with preparation of an S35 implementation proposal, without a priority claim. The literature screen itself does **not** authorize S35 coding or execution. The plan's separate owner-approval checkpoint remains in force. S35 must also preserve the frozen source-only population and discovery/holdout firewall.

## 9. References

1. Chai, A. B. Z., Lau, B. T., Tee, M. K. T., & McCarthy, C. (2023). Comparative analysis of regional variations in road traffic accident patterns with association rule mining. *EAI Endorsed Transactions on Pervasive Health and Technology, 9*. https://doi.org/10.4108/eetpht.9.3173
2. Ding, W., Eick, C. F., Yuan, X., Wang, J., & Nicot, J.-P. (2011). A framework for regional association rule mining and scoping in spatial datasets. *GeoInformatica, 15*(1), 1–28. https://doi.org/10.1007/s10707-010-0111-6
3. Lin, X., Mukherji, A., Rundensteiner, E. A., Ruiz, C., & Ward, M. O. (2013). PARAS: A parameter space framework for online association mining. *Proceedings of the VLDB Endowment, 6*(3), 193–204. https://doi.org/10.14778/2535569.2448953
4. Du, L., Huang, F., Lu, H., Chen, S., & Guo, Q. (2024). An association rule mining-based modeling framework for characterizing urban road traffic accidents. *Sustainability, 16*(23), 10597. https://doi.org/10.3390/su162310597
5. Xiao, N., Xiao, T., Huang, B., Yang, J., Huang, X., Miao, Y., Wu, H., & Wang, W. (2026). Association rule mining identifies baseline clinical patterns associated with pulmonary infection in adults with acute leukemia: Development and temporal validation of rule-derived prediction models. *Frontiers in Oncology, 16*, 1902892. https://doi.org/10.3389/fonc.2026.1902892
6. Meinshausen, N., & Bühlmann, P. (2010). Stability selection. *Journal of the Royal Statistical Society: Series B (Statistical Methodology), 72*(4), 417–473. https://doi.org/10.1111/j.1467-9868.2010.00740.x

## 10. Evidence and validation

- Primary article text/pages inspected for Chai et al.: abstract and publication data; preprocessing and method; support/confidence/lift equations; rules thresholds and regional results; limitations and references.
- Primary article text inspected for Ding et al.: regional mining/scoping motivation, regional validity, method framework and region discovery/scoping distinctions.
- Primary article text inspected for Lin et al.: definition of stable regions as invariance of the generated ruleset across support/confidence parameter settings; distinction from geographic stability.
- Primary article page and methods/results inspected for Du et al.: single-province clustered analysis and association-rule/CBA methodology.
- Primary open-access article inspected for Xiao et al.: publication date, development/temporal cohorts, multiple-imputation recurrence stability definition, and holdout model evaluation.
- Repository evidence reconciled against `EXTENSION_IMPLEMENTATION_PLAN.md`, `EXTENSION_METHOD_SPECIFICATION.md`, `EXTENSION_STEP_02_EXECUTION.md`, the S32/S33/S34 Master Guide sections, and the received input-audit/test outputs.
- No experiments, tests, Spark jobs, or dataset reads were run for S32.
