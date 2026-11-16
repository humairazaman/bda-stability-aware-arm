# Original Paper Analysis and Paper-to-Requirement Matrix

Operational records: BDA-STEP-04 / S01, BDA-STEP-05 / V01, BDA-STEP-06 / S02.
Date: 16 November 2026. Scope: scientific specification and documentation only.

## 1. Authority, evidence and verification limits

Primary scientific reference: S. Kuptabut and S. Songleknok (2025), *Association Rule Mining of Road Traffic Accidents in Thailand*, Engineering, Technology & Applied Science Research 15(6), 28613–28621, DOI 10.48084/etasr.12933. The paper declares CC BY 4.0.

Local source:
`/mnt/c/Users/PMLS/Desktop/MS/3rd-Semester/big data/Project/project-guide/1.Association Rule Mining of Road Traffic Accidents in Thailand.pdf`

Local SHA-256: `3edf2f69f698a0e3ae8cbf8d01e891fbf6e8cb9b93206f1f01b9112297eea1b6`.

STEP-04 used publisher text because local Linux readers were absent and publisher screenshots failed. This historical limit was resolved in BDA-STEP-05: the existing Windows Runtime Windows.Data.Pdf renderer, called through Windows PowerShell, rendered the actual local PDF without installation or source replacement. All nine local pages were viewed; Tables I–VII, Figures 1–4, equations (1)–(3), and the conflicting Results/Conclusion counts were visually inspected. Temporary viewing images were placed only in /tmp/bda-step-05-visual/; they are not permanent research artifacts. Local highlights were already present and were not added by this step. Publisher/local byte identity remains unasserted and is unnecessary for the observations now tied directly to the fingerprinted local source.

V01 is VERIFIED for local visual inspection. Exact unlabeled bar heights remain unavailable (U16); unresolved mathematical meaning is recorded in U19 rather than hidden by a corrected transcription.

Implementation reference: MASTER_IMPLEMENTATION_GUIDE.md, Version 1.0, prepared 11 November 2026, in the same directory. S01/S02 and the methodology specification were read. STEP-01 documented equivalent DOCX content after full comparison; that earlier comparison is historical evidence, not repeated here. Supporting checklist/tracker remain planning snapshots.

Pagination below uses one-based PDF pages followed by printed page: p1=28613 through p9=28621.

### Labels and status semantics

- [P]: explicitly reported in the paper; extraction caveats still apply.
- [D]: proposed reproduction engineering requirement; not an author parameter and not algorithm approval.
- [U]: unspecified, ambiguous, contradictory, or awaiting reliable extraction.
- VERIFIED: a bounded statement/requirement is traceable in paper text; no local experiment is implied.
- PARTIAL: some method/target evidence exists, but interpretation or visual/source verification remains.
- BLOCKED: faithful dependent computation cannot proceed until the cited issue is addressed.

S01 is VERIFIED for the bounded methodology-specification and evidence-inventory task after STEP-05 visual inspection. Individual computational requirements remain PARTIAL/BLOCKED as listed below. No unknown author parameter or empirical reproduction is thereby verified; no local CSVs were parsed or compared with paper counts.

## 2. Reconstructed methodology

[P] Section II and Figure 1 describe four modules: source data, preprocessing, imbalance handling, and association-rule mining. The analysis is conducted separately by province. Preprocessing selects/group attributes and one-hot encodes them; imbalanced-learn SMOTE-Tomek balances severity; Apriori yields frequent itemsets, followed by severity-related CARs, lift evaluation, and redundancy pruning.

[P] TRAMS, administered by the Ministry of Transport's Information and Communication Technology Center, supplied records for 2019–2024 on highways, rural roads and expressways (II.A, p2/28614). The paper reports 129,033 items and 37 source attributes. Bangkok, Chonburi and Nakhon Ratchasima are selected as the three highest-count provinces. Table I totals sum to 24,037; this selected total is also used by the guide. It is a derived sum here, not a verified local record count.

[P] II.B.1 (p3/28615) excludes 28 attributes and says 10 remain. Examples excluded are reported date, reported time, latitude, longitude, route number and accident code. The full 37-field schema and all 28 exclusions are not listed. Table II lists nine entries: accident time, road type, accident month, vehicle type, location, accident characteristics, cause, weather, severity. Eight predictors plus severity is consistent with those nine entries, but does not resolve the claim of ten. Moreover, 37 minus 28 equals nine. [U] No tenth field is invented.

### Table II category specification (p3/28615)

| Factor | [P] reported codes/meaning | [U] missing detail |
|---|---|---|
| Time | T1 00:00–03:00; T2 03:01–06:00; T3 06:01–09:00; T4 09:01–12:00; T5 12:01–15:00; T6 15:01–18:00; T7 18:01–21:00; T8 21:01–24:00 | Seconds between displayed minute bounds, 24:00 rollover, source precision/timezone |
| Road | HIG national highway/Department of Highways; RUR rural road/Department of Rural Roads; EXP expressway/Expressway Authority | Raw-to-code lookup and unknown jurisdiction |
| Month | M1…M12 | Source date field/calendar parsing |
| Vehicle | Examples MOT motorcycle; PIT pickup truck; CAR car; 6WT six-wheel truck; TRA trailer | Full lookup and multiple vehicles |
| Location | Examples ROA road; SLR slope road; WIC wide curve; 63 source values grouped into 25 | Complete grouping |
| Characteristics | Examples REA rear-end; ROL rollover; CWO collision with obstacles on roadway; HEC head-on; CWP pedestrians; 92 values grouped into 30 | Complete grouping |
| Cause | Examples ESL exceeding speed limit; PVA sudden pedestrian/vehicle/animal crossing; DRO drowsy driving; VED vehicle defect | Full lookup, primary vs multiple causes; extracted PVA wording contains a typographical irregularity |
| Weather | CLE clear sunny; FOG foggy; RAI rainy; CLO cloudy; OTH other | OTH retention vs later removal of other/meaningless columns |
| Severity | FATAL Fatalities; MAJOR Serious injuries; MINOR Minor injuries | Exact source fields, mixed outcomes and unit of observation |

[P] II.B.2 defines FATAL if at least one death was reported and MINOR for minor/no injuries. MAJOR is serious injuries. [U] A complete mutually exclusive priority rule and person-versus-incident unit are not supplied; Table I/III headings refer to individuals.

[P] II.B.3 (p4/28616) uses binary indicators, removes columns for NULL/meaningless other values and reports 132 binary attributes. [U] This does not establish row deletion, imputation, the exact removed categories, whether OTH weather survives, or whether severity is included among 132.

[P] II.C (p4) names imbalanced-learn and applies SMOTE then Tomek link cleaning. [U] Version, seed, sampling strategy, neighbors, cleaning classes, duplicate treatment, and synthetic fractional indicator handling are absent. Standard SMOTE interpolation cannot silently be treated as valid binary transactions. Neither rounding nor replacing SMOTE with another sampler is authorized as an author method.

[P] II.D (p4–5) specifies Apriori, CARs with severity appearing on RHS, support/confidence filtering, lift evaluation and confidence-ordered pruning. [U] Compound RHS examples prevent assuming RHS is severity alone. The pruning example keeps a rule with a larger consequent and higher lift, but supplies no complete comparator/tie policy.

### Equations (1)–(3), p5/28617

[P] Visually checked in STEP-05 on local p5/28617. Let R_A and R_B denote sets of records containing itemsets A and B. Equation (1) visibly prints:

`support(A => B) = support(A union B) = |R_A union R_B| / total number of records`.

The numerator uses a UNION symbol between RECORD SETS. Read literally, this counts records containing A OR B. By contrast, support of the ITEMSET A union B normally counts records containing both A and B, i.e. |R_A intersection R_B|/N. The guide's joint-count formula therefore differs from the paper's literal expanded numerator. This is a visible source ambiguity, not an extraction error; U19 remains OPEN. No silent replacement is authorized.

[P] Equation (2) visibly reads `confidence(A => B) = support(A union B) / support(A)`; its denominator is antecedent support, not consequent support.
[P] Equation (3) visibly reads `lift(A => B) = support(A union B) / (support(A) * support(B))`.

[D] The coherent standard interpretation proposed by the guide uses joint occurrence for support(A union B); it is an engineering interpretation pending U19 resolution, not a literal transcription of equation (1)'s record-set numerator. An OR interpretation would change supports and can violate the conditional-probability meaning of confidence. Confidence/lift numerators inherit this ambiguity. [U] Original versus balanced population, fractional synthetic treatment, and zero-denominator behavior remain unspecified. [D] Require explicit population IDs and undefined-denominator flags. No metric implementation was created.

## 3. Paper-to-requirement matrix

Each row links evidence/parameters to a proposed [D] requirement, output and acceptance criterion. Status concerns methodological readiness; all actual implementation outputs are future artifacts.

| ID / component | Paper evidence | [P] method / parameters | [U] missing information | [D] reproduction requirement | Expected output | Validation criterion | Issue dependency | Status |
|---|---|---|---|---|---|---|---|---|
| M01 Source scope | II.A p2; ref [13] p9 | TRAMS 2019–2024, 129033, 37 attributes | Snapshot/version/URLs/date and full schema | Fingerprint six originals and profile without changing bytes | Source manifest/schema profile | Explicit counts vs 129033; deviations explained | U01 | BLOCKED |
| M02 Provincial subsets | II.A p3; Table I | Three named provinces; 5465/6902/11670 | Aliases, unit, exclusions | Preserve province/event provenance and compare cells | Province audit | Table I cells matched or explained | U01,U04 | PARTIAL |
| M03 Selection | II.B.1 p3; Table II | 28 excluded; says 10 retained; table has nine | Full exclusions/tenth field | Evidence-based source-to-factor map; retain contradiction | Attribute specification | All factors accounted for; no invented field | U02 | BLOCKED |
| M04 Time/month | Table II p3 | T1–T8, M1–M12 | Seconds, calendar/timezone/24:00 | Freeze interval/date interpretation | Temporal codebook | Every boundary defined, no unexplained gaps | U05 | PARTIAL |
| M05 Road/weather | Table II; II.B.3 p3–4 | HIG/RUR/EXP; CLE/FOG/RAI/CLO/OTH | Source lookup and other removal | Version mappings and excluded tokens | Codebook | No silent raw-value recoding | U03,U06 | PARTIAL |
| M06 Vehicle/cause | Table II; Fig.3 p3–4 | Example vehicle/cause tokens | Full map and multiplicity | Specify event-level multi-value policy | Mapping/multiplicity audit | No accident row multiplication | U03,U07 | BLOCKED |
| M07 Location/collision | II.B.2; Table II p3 | 63→25; 92→30 | Complete membership lists | Recover grouping or label approved reconstruction | Versioned grouping specification | Cardinality is justified, not forced | U03 | BLOCKED |
| M08 Severity | II.B.2; Tables I/III p3–4 | FATAL death>=1; serious; minor/no injury | Mixed outcomes, fields, individual/incident unit | Explicit priority and unit audit | Severity specification/counts | One justified class/event and Table I comparison | U04 | BLOCKED |
| M09 Missing values | II.B.3 p4 | Remove NULL/meaningless columns | Rows vs columns, exact categories, OTH | Explicit missing/other matrix policy | Missing-data specification | Every exclusion traceable | U06 | BLOCKED |
| M10 One-hot | II.B.3 p4 | 0/1; 132 binary attributes | Severity inclusion/vocabulary scope | Preserve semantics and compare 132 transparently | Vocabulary/dimension report | Binary validity and exclusive severity | U02,U03,U06,U07,U08 | BLOCKED |
| M11 Resampling | II.C; Table III p4 | imbalanced-learn SMOTE-Tomek by provincial analysis | Seed/version/neighbors/strategy/fractions | Record parameters; block mining invalid indicators | Sampling protocol; later class/value audit | Table III comparison; valid transactions | U09,U10 plus M10 | BLOCKED |
| M12 Itemsets | II.D.2 p5 | Apriori; support 0.01–0.04 | Library/version/max length/exact boundary | Freeze evidence-backed itemset policy | Itemset protocol/counts | Count/N, downward closure; no silent length cap | U09,U11,U12 | BLOCKED |
| M13 CAR generation | II.D.3 p5; Tables V–VII | Severity appears in RHS; confidence 0.4–0.7 | Extra RHS permitted? severity in antecedent? | Preserve strict vs compound interpretations as unresolved | Rule-family specification | Disjoint sides; class policy; example-rule traceability | U13,U12 | BLOCKED |
| M14 Metrics | II.D eqs.(1)–(3) p5 | Support/confidence/lift | Literal record-set union conflicts with joint support; exact population | Resolve U19; explicit N/guards | Metric specification | Hand-count validation later; correct denominator | U19; U09,U13 for population | BLOCKED |
| M15 Threshold grid | III.A/Table IV p5; Fig.4 p6 | Support .01,.02,.03,.04; confidence .4,.5,.6,.7; selected .01/.4 | Boundary and unlabeled figure source data | 48 province×support×confidence combinations if fully crossed [D] | Grid specification | Separate attribute-combination counts from rule counts | U12,U16 | PARTIAL |
| M16 Lift filter | II.D.4 p5 | Lift>1 described as positive/interesting | Whether/how enforced | Register filter before pruning; do not infer from examples | Lift policy | Rejection reasons and population preserved | U14 | PARTIAL |
| M17 Pruning | II.D.5 p5 | Confidence descending; common antecedent; consequent superset example | Comparator, ties, lift interaction | Formal deterministic policy after evidence | Pruning specification/trace | Published example and nine counts compared | U15,U13,U14 | BLOCKED |
| M18 Numerical targets | III.B p6–7; IV p8 | Nine raw/pruned pairs, 30 examples | 341 vs342 Bangkok MAJOR | Keep conflicting targets and decimals | Target ledger below | All tables/rows traced, no fabricated result | U17,U18 | PARTIAL |
| M19 Figures | Figs.1–4 p2,4,6 | Workflow/distributions/threshold analysis | Exact unlabeled bar data behind plots | Account for each image; no guessed bars | Figure ledger | Visual/data verification before plot reproduction | U16 | PARTIAL |
| M20 Evaluation | III.C/IV p7–9 | Descriptive patterns, threshold exploration, pruning | No executable scoring/classification protocol | Compare association outcomes; no invented predictive accuracy | Comparison plan | Explicit reproduction scope and limitations | M01–M19 | PARTIAL |

## 4. Published numerical targets

These are author-reported targets, visually checked against the local PDF in STEP-05, except explicitly identified arithmetic totals. No values in this section are local experiment results.

### Table I — Road traffic accident severity levels (p3/28615)

The original header refers to numbers of individuals affected.

| Province | Fatalities | Serious injuries | Minor injuries | Total |
|---|---:|---:|---:|---:|
| Nakhon Ratchasima | 549 (10.05%) | 312 (5.71%) | 4604 (84.25%) | 5465 |
| Chonburi | 292 (4.23%) | 266 (3.85%) | 6344 (91.92%) | 6902 |
| Bangkok | 208 (1.78%) | 255 (2.19%) | 11207 (96.03%) | 11670 |

Arithmetic check: each row's counts sum to its total; combined total=24037. Published percentages are preserved without correcting rounding (Nakhon percentages sum to 100.01%).

### Table III — Data after SMOTE-Tomek (p4/28616)

| Province | Fatalities | Serious injuries | Minor injuries | Derived total |
|---|---:|---:|---:|---:|
| Nakhon Ratchasima | 4582 | 4585 | 4569 | 13736 |
| Chonburi | 6334 | 6336 | 6330 | 19000 |
| Bangkok | 11194 | 11195 | 11184 | 33573 |

Derived grand total=66309. The table's class counts are not exactly equal after cleaning; do not force equality or tune a seed simply to match.

### Table IV — Chonburi Fatalities attribute-count analysis (p5/28617)

| Minimum support | Confidence 0.4 | 0.5 | 0.6 | 0.7 |
|---|---:|---:|---:|---:|
| 0.01 | 18 | 10 | 10 | 10 |
| 0.02 | 9 | 8 | 8 | 7 |
| 0.03 | 7 | 7 | 7 | 6 |
| 0.04 | 6 | 5 | 5 | 5 |

[P] Caption calls these numbers of attributes; III.A describes distinct LHS attribute combinations. [U] Exact counting unit requires clarification. These are NOT Fig.4 rule counts. At .01/.4, III.A separately reports 460 Chonburi Fatalities rules.

### Raw → pruned rule counts (III.B p6–7)

| Province | Class | Raw | Pruned (Results) |
|---|---|---:|---:|
| Chonburi | FATAL | 460 | 302 |
| Chonburi | MAJOR | 470 | 248 |
| Chonburi | MINOR | 4684 | 3481 |
| Bangkok | FATAL | 322 | 246 |
| Bangkok | MAJOR | 543 | 341 |
| Bangkok | MINOR | 5288 | 4472 |
| Nakhon Ratchasima | FATAL | 987 | 688 |
| Nakhon Ratchasima | MAJOR | 258 | 141 |
| Nakhon Ratchasima | MINOR | 3485 | 2612 |

Derived totals: 16497 raw, 12531 pruned using Results=341, or 12532 using Conclusion=342. IMPORTANT: the guide states 12030 retained, which does not equal the sum of its own nine target cells. Do not propagate 12030 as an uncontested target. Conclusion p8/28620 gives Bangkok MAJOR=342 while III.B.2 p6/28618 gives 341. U17 records both conflicts; no authoritative correction is chosen.

### Tables V–VII — Published example-rule ledger

The following preserves extracted token order and numeric precision, including compound RHS. All 30 rows, token sides and 90 metric cells were visually compared in STEP-05 and match the existing ledger; no numerical target was changed. These 30 examples are not complete rule sets. No item or number has been altered to make the rules appear internally consistent.

| Table/row | Antecedent | Consequent | Support | Confidence | Lift |
|---|---|---|---:|---:|---:|
| V.1 | MOT, REA, T1, CLE, HIG | FATAL | 0.010316 | 0.890909 | 2.672446 |
| V.2 | ESL, ROA, MOT, T1, CLE, HIG | FATAL | 0.016263 | 0.882857 | 2.648293 |
| V.3 | MOT, HIG, ROA, ESL, ROL | FATAL | 0.017474 | 0.757991 | 2.273733 |
| V.4 | PIT, HIG, RAI, ROA, ESL, ROL | FATAL | 0.010158 | 0.419565 | 1.258563 |
| V.5 | T8, ROA, ROL, CLE, HIG | MAJOR | 0.011000 | 0.641104 | 1.922503 |
| V.6 | T7, CAR, HIG, ROA, CLE | MAJOR | 0.012842 | 0.520256 | 1.560111 |
| V.7 | T7, HIG, ROA, CLE, ESL, REA | MAJOR | 0.011526 | 0.496599 | 1.489169 |
| V.8 | ESL, T5, ROA, CAR, REA, HIG | MINOR | 0.017000 | 0.952802 | 2.859912 |
| V.9 | ROL, CLE, TRA, HIG | MINOR | 0.015105 | 0.950331 | 2.852495 |
| V.10 | VED, ROL, HIG | MINOR | 0.011789 | 0.949153 | 2.848957 |
| VI.1 | CWP, CLE | FATAL, HIG | 0.019599 | 0.774118 | 2.886755 |
| VI.2 | T1, MOT, RUR | FATAL | 0.010514 | 0.769063 | 2.306571 |
| VI.3 | CLE, MOT, SLR, RUR | FATAL | 0.017067 | 0.506631 | 1.519487 |
| VI.4 | T1, CLE, RUR, SLR | MAJOR | 0.010157 | 0.736501 | 2.208714 |
| VI.5 | ESL, MOT, T7 | MAJOR | 0.010008 | 0.724138 | 2.171638 |
| VI.6 | CLE, PIT, ESL, T1, ROA | MAJOR | 0.012838 | 0.550117 | 1.650751 |
| VI.7 | ROA, M10, CAR | MINOR, HIG | 0.011587 | 0.977387 | 3.320228 |
| VI.8 | ROL, HIG, RAI, ESL | MINOR | 0.011259 | 0.887324 | 2.663638 |
| VI.9 | ESL, ROA, CAR, M10, HIG | MINOR | 0.010246 | 0.974504 | 2.925343 |
| VI.10 | CAR, ESL, REA, T3, ROA | MINOR | 0.012391 | 0.941176 | 3.469652 |
| VII.1 | ESL, PIT, ROA, HEC, CLE, HIG | FATAL | 0.010119 | 0.891026 | 2.671132 |
| VII.2 | ESL, ROA, CWP, HIG | FATAL | 0.014779 | 0.886463 | 2.657454 |
| VII.3 | CLE, T2, REA, HIG, ROA | FATAL | 0.012449 | 0.766816 | 2.298775 |
| VII.4 | HEC, PVA, HIG | CLE, MAJOR | 0.010847 | 0.723301 | 2.427972 |
| VII.5 | ROA, MOT, CLE, PVA, HIG | MAJOR | 0.010629 | 0.648889 | 1.943978 |
| VII.6 | ROL, CAR, ESL, HIG, T1, ROA | CLE, MAJOR | 0.017036 | 0.479508 | 1.60961 |
| VII.7 | ESL, 6WT, ROL | MINOR, HIG | 0.011357 | 0.987342 | 3.038111 |
| VII.8 | ESL, T5, PIT, ROA, ROL | MINOR, HIG | 0.010920 | 0.980392 | 3.016729 |
| VII.9 | ESL, RAI, T5, ROL | MINOR, HIG | 0.011794 | 0.947368 | 2.915110 |
| VII.10 | CLE, ROL, HIG, DRO, ROA | MINOR | 0.013104 | 0.714286 | 2.147391 |

Table V is Chonburi (p6/28618); VI Bangkok and VII Nakhon Ratchasima (p7/28619).

[U] Table V.2 adds ESL and ROA to the antecedent of V.1 with the same FATAL consequent yet reports larger support. Under a single common transaction population, support of a superset cannot increase. Table VI.10 has a single MINOR RHS but its confidence/lift implies a different class prevalence than other single-MINOR examples. These are diagnostic inconsistencies, not permission to repair published numbers; see U18. Interpretation of different runs/populations is unverified.

## 5. Table/figure/equation coverage and experiment mapping

| Paper object | Page | Scientific role / expected future comparison | Verification status |
|---|---|---|---|
| Table I | p3/28615 | Baseline province/severity cells → S17/S25/S31 | All counts/percentages/totals visually matched; unit unresolved |
| Table II | p3/28615 | Factor/category specification → S18–S21 | Nine entries/examples visually matched; incomplete mappings |
| Table III | p4/28616 | Resampling class targets → S26/S31 | Nine cells visually matched |
| Table IV | p5/28617 | Threshold-dependent attribute counts → S23/S30/S31 | Sixteen cells visually matched; counting unit unresolved |
| Table V | p6/28618 | Ten Chonburi rules → S23/S28/S31 | All ten rows and metrics visually matched in STEP-05 |
| Table VI | p7/28619 | Ten Bangkok rules → S23/S28/S31 | All ten rows and metrics visually matched in STEP-05 |
| Table VII | p7/28619 | Ten Nakhon rules → S23/S28/S31 | All ten rows and metrics visually matched in STEP-05 |
| Figure 1 | p2/28614 | Four-module workflow → pipeline specification S24/S30 | Boxes, arrows and provincial outputs visually inspected; see section 9 |
| Figure 2 | p4/28616 | Provincial severity distributions → S17/S30 | Axes/legend visually checked; exact unlabeled bars not claimed |
| Figure 3 | p4/28616 | Provincial main-vehicle distributions → S18/S30 | Axes/legend visually checked; exact unlabeled bars unavailable |
| Figure 4 | p6/28618 | Chonburi rules vs support/confidence → S30/S31 | Sixteen point labels visually transcribed in section 9; distinct from Table IV |
| Equation 1 | p5/28617 | Support → S22/S28 | Visually read; literal record-set union ambiguity U19 |
| Equation 2 | p5/28617 | Confidence → S22/S28 | Visually read; numerator inherits U19; denominators confirmed |
| Equation 3 | p5/28617 | Lift → S22/S28 | Visually read; numerator inherits U19; denominators confirmed |

[P] III.A uses threshold exploration and rule/attribute coverage to select .01/.4. III.B reports pruning counts/examples; III.C and IV interpret provincial patterns. No held-out classification accuracy, test split, fitted classifier decision rule, or causal identification is established by these reported procedures. p9/28621 explicitly describes future CBA predictive evaluation on new datasets. [D] Reproduction must report association statistics and numerical agreement, not invent accuracy or infer causation. Spark/regional holdout/stability belong to the proposed extension, not this original methodology.

## 6. Discrepancies with the guide and within the paper

1. The guide's 12030 retained total is arithmetically inconsistent with its own per-class targets; Results-derived sum is 12531.
2. Guide omits the Conclusion's Bangkok MAJOR=342 alternative; Results says 341. Preserve both (U17).
3. The guide's 24037 selected records is supported as the sum of Table I totals, but the paper's header says individuals. Do not silently equate persons and incidents (U04).
4. Guide labels strict severity-only extension CARs, whereas original-paper examples include additional RHS items. The two pipelines must preserve their own policies (U13).
5. Guide offers tentative fatal-first severity coding and a separated severity label for one-hot construction. These are [D], not fully specified author parameters (U04/U08).
6. STEP-05 closes V01 through local rendering; Figure 4 point labels are exact, Figures 2/3 unlabeled bar values remain open under U16. Equation (1) literal record-set union differs from guide joint occurrence (U19).
7. Paper III.B.2 refers to Table IV for Bangkok example rules although the actual example table is VI; Chonburi narrative times/month and some row descriptions also conflict with Table V. Preserve table tokens and record prose contradictions under U18.

## 7. Dependency map and permissible independent work

| Future activity | Required scientific gates | May proceed independently after separate approval | Blocked activity |
|---|---|---|---|
| Source/schema normalization S14–S16 | U01 scope/identity; event and column evidence | Immutable inventory/manifests and read-only S15 profiling can inform issues | Unjustified exclusion, deduplication, or claiming paper snapshot equality |
| Severity coding S17/S19 | U04 and source field semantics | Describe candidate priority policies without applying them | Final class labels/count equivalence |
| One-hot S18–S21 | U02–U08 including complete mappings | Draft schema/token conventions [D] | Frozen faithful 132-column author input |
| SMOTE-Tomek S26 | Valid one-hot; U09,U10 | Specify audit requirements | Resampling presented as faithful author execution without settings; mining fractional indicators |
| Apriori S27 | U09,U11,U12; valid transactions | Mathematical/toy validation plan [D] | Mining on invalid/unjustified balanced transactions |
| Rule generation S28 | U13,U12; metric population M14 | Document alternative RHS families | Choose strict/compound RHS silently |
| Pruning S29 | U15,U14,U13 | Transcribe published example | Final exact count claim with arbitrary comparator |
| Comparison S31 | All upstream lineage; U16–U19 | Maintain target ledger with contradictions | Claim exact reproduction or repair targets to force agreement |

Provenance work does not require every grouping/algorithm ambiguity to be solved. Conversely, permission to inventory sources does not authorize scientific processing. At STEP-04/05 these activities were future scope and no S02 search had occurred. STEP-06 now investigates public sources; author contact, CSV profiling, code implementation and experiments remain unperformed. Section 10 provides current gates.

## 8. S01 disposition

S01 is VERIFIED for the bounded specification task following STEP-05 local visual inspection. All twenty components, seven tables, four figures, equations and U01–U18 are accounted for; U19 adds the newly visible equation ambiguity. V01 is VERIFIED; all U issues remain OPEN. This status certifies a traceable account of reported and unresolved methodology, not that the methodology is executable without further decisions or that reproduction succeeded.

Historical STEP-05 recommendation: S02, prioritizing U01/U03/U09/U13/U15 and addressing U19 before metric implementation. STEP-06 completes that bounded investigation below; the next task is BDA-STEP-07 implementation protocol freeze. No experiment was performed.

## 9. STEP-05 visual verification observations

### Table comparison

| Table | Local page / printed page | Compared content | Result / required correction |
|---|---|---|---|
| I | 3 / 28615 | Nine class counts, nine percentages, three totals and person-based header | Match section 4; no numeric edit |
| II | 3 / 28615 | Nine rows, T1–T8, road/month/weather/severity codes and vehicle/location/collision/cause examples | Match section 2; ten-vs-nine contradiction remains; PVA literally contains “ananym”, not a silently corrected full codebook |
| III | 4 / 28616 | All nine post-SMOTE-Tomek cells | Match section 4; no numeric edit |
| IV | 5 / 28617 | Four support/four confidence labels and sixteen cells | Match section 4; caption says attributes, prose says LHS combinations |
| V | 6 / 28618 | All ten antecedents/consequents and thirty metric values | Match ledger, including support 0.010316 in V.1 and 0.016263 in V.2; inconsistency is in source |
| VI | 7 / 28619 | All ten rules and thirty metric values | Match ledger; VI.1 and VI.7 have compound RHS; VI.10 lift is visibly 3.469652 |
| VII | 7 / 28619 | All ten rules and thirty metric values | Match ledger; VII.6 lift visibly 1.60961; compound RHS retained |

No table value was unreadable at the inspection resolution. Verifying a printed number does not validate its mathematical consistency.

### Figures: exact observations versus interpretation

- Figure 1, p2/28614: four modules and arrows are readable. Dataset selection precedes relevant-attribute selection and grouping; three province branches feed one-hot encoding, SMOTE-Tomek, then support/confidence selection, Apriori, CAR generation, lift evaluation and pruning, yielding separate provincial rule sets. There are no statistical axes or numerical series. This confirms the documented workflow.
- Figure 2, p4/28616: x axis “Accident severity levels”, categories FATAL/MAJOR/MINOR; y axis “Number of items”, ticks 0–12000 in steps of 2000. Legend Bangkok blue, Chonburi orange, Nakhon Ratchasima gray. MINOR bars are much higher than other classes (qualitative observation). There are no exact bar-value labels; do not present heights as independently extracted Table I numbers. Unit/denominator ambiguity remains U04/U16.
- Figure 3, p4/28616: x axis “The main types of vehicles”; y axis “Number of items”, ticks 0–5000 in steps of 500. Same province/color legend. Visible categories read 6WT, 79WT, BIC, BUS, CAR, ETA, MN, MOT, PEC, PED, PIT, TRA, TRI, VAN. The small rotated label read as “MN” is tentative at this scale; its exact spelling and expansion remain uncertain under U16/U03 and are not a certified codebook mapping. Bars have no numeric value labels. CAR/PIT prominence is graphical interpretation only; no exact counts are estimated.
- Figure 4, p6/28618: x axis “Confidence Thresholds” at 0.4/0.5/0.6/0.7; y axis “Number of Rules”, ticks 0–500 in steps of 50. Legend sup 0.01 blue, sup 0.02 orange, sup 0.03 gray, sup 0.04 yellow. Unlike Figures 2/3, each plotted point has a readable integer label. The low-end labels 6 and 3 belong to support 0.03 and 0.04 respectively.

Exact Figure 4 point-label transcription (not Table IV attribute counts):

| Support | Confidence 0.4 | 0.5 | 0.6 | 0.7 |
|---|---:|---:|---:|---:|
| 0.01 | 460 | 279 | 205 | 73 |
| 0.02 | 189 | 146 | 109 | 33 |
| 0.03 | 82 | 53 | 42 | 6 |
| 0.04 | 70 | 41 | 30 | 3 |

The caption identifies Chonburi; surrounding p5 discussion associates the 460 case with fatality analysis. Do not generalize these 16 values to all severity groups.

### Target contradictions and issue-ID crosswalk

All nine local pages were visually inspected. No aggregate 12,030 (or 12030) was found in the paper. The guide explicitly supplies it, while its listed Results-based cells sum to 12,531. This is an unsupported guide aggregate, not a paper total to reproduce. The sum is derived, not a substituted author total.

Local Results III.B.2, p6/28618, right column below Table V: Bangkok pruned counts 246, **341**, 4472.
Local Conclusion IV, p8/28620, right column: Bangkok pruned counts 246, **342**, 4472.
Both are visually confirmed. No authoritative resolution is present; both remain in the record.

The STEP-05 request calls the Bangkok discrepancy “U18”; the existing register already assigns it to U17 together with aggregate conflicts and assigns example-rule/prose consistency to U18. Preserve these existing IDs: request U17 maps to registered U17 (aggregate); request U18 maps to registered U17 (Bangkok subissue), cross-referenced under U18. Nothing was silently renumbered or closed.

Source highlights visible in the rendered local PDF predate this step. Temporary page PNGs are viewing aids only; durable evidence consists of source hash, exact local page locations, observations here and the STEP-05 log.


## 10. STEP-06 / S02 — Implementation gates and controlled reconstruction

Date: 16 November 2026. The [current issue assessment and primary-source ledger](DECISION_LOG.md#step-06--s02--evidence-investigation-and-current-classification) govern this section. Sections 2–6 preserve original paper facts, contradictions and published targets. The original matrix identifies faithful-computation gaps; it does not forbid independent early source auditing.

### Evidence-backed conclusions

- [P] Paper II.A/p2 describes TRAMS national road events, 2019–2024. Official MOT metadata confirms event-record scope, separate event/report fields and casualty-count fields; it does not identify the paper's historical byte snapshot. [D] A source event is the proposed independent transaction unit; no local record count is inferred from metadata.
- [P] Table II/p3 lists eight predictors and severity, while prose says ten retained. Compound RHS examples in Tables VI/VII/p7 preclude treating severity-only RHS as the only paper-consistent possibility. [U] Complete author selection/enumeration remains unavailable.
- [U] Official field dictionaries do not supply the authors' complete location/collision maps or 132-column vocabulary. No authenticated supplement was located in the bounded public search. This is an access/search result, not proof that none exists.
- [D] Current SMOTE source interpolates then casts to input dtype. Both floating fractions and integer truncation can invalidate a categorical transaction; a binary-only check cannot validate all factors. Library defaults are reference behavior, never recovered author settings.
- [P/U] Equation (1), p5/28617, conflicts with joint-occurrence prose/standard itemset semantics. [D] Proposed joint support, confidence and lift, the mathematical OR counterexample, explicit undefined cases and the unresolved author-intent limitation are recorded as R19, not a silent correction.

Official metadata, library URLs, inspected source revision, public-search limits and issue-specific paper references are in DECISION_LOG.md (D1–D4, A1–A2, L1–L8). These conclusions do not establish that local CSV columns conform to the current online dictionary.

### Ten implementation gates

Readiness expresses sufficient evidence, not permission to execute during this documentation-only task. Original-author fidelity and independent reconstruction are separate claims. All controlled proposals require STEP-07 freeze and subsequent scoped implementation approval.

| Gate / stage | Current category | Relevant issues / dependency | Exact advancement and validation criterion |
|---|---|---|---|
| G01 Source inventory and hashing (S13/S14) | READY NOW | U01 limits historical equivalence, not current fingerprinting | Record six immutable files, sizes, SHA-256, official resource links and unknown download/snapshot fields honestly; verify manifest against unchanged bytes. No claim hashes prove paper identity |
| G02 CSV schema and row profiling (S15) | READY NOW after G01 | U01/U04/U07 inform interpretation; later mining unknowns do not block | Approve read-only profiling; preserve bytes; report encoding, parser configuration, malformed rows, actual schema/year ranges, event IDs/duplicates and casualty/count distributions. Distinguish physical lines from parsed records. Do not filter/deduplicate to match129033 |
| G03 Canonical schema (S16/S17) | READY WITH CONTROLLED ASSUMPTIONS after G02 | U01/U02/U04/U05/U06/U07; R01/R02/R04–R07 | Freeze raw-to-canonical column/typing contracts from observed schema; preserve source file/row identity and rejected-row reasons; reconcile input=accepted+quarantined. No irreversible exclusions or unproven deduplication |
| G04 Category mapping (S18) | BLOCKED for exact author maps; controlled independent route after G02/G03 | U03/U05/U06/U07; R03/R05–R07 | Author-equivalent route needs complete authenticated memberships. Independent route needs reviewed, versioned mappings over observed categories, explicit unmatched policy, boundary fixtures and deviation label. Never force25/30 by arbitrary merging |
| G05 Severity coding (S19) | READY WITH CONTROLLED ASSUMPTIONS after G02/G03 | U04/U06; R04 | Approve event priority and mixed/zero/unknown policy; validate source field semantics, nonnegative counts, exclusive label, exclusions and provincial reconciliation. Compare Table I without tuning classifications to it |
| G06 One-hot representation (S20/S21) | BLOCKED for exact132; controlled independent route after G04/G05 | U02/U06/U07/U08; R08 | Authenticated author vocabulary resolves exact route. Independent route needs frozen mapping/token schema, X/y separation, severity excluded from sampler X, per-factor validity and shared vocabulary audit. Report actual predictor and class dimensions, not padded132 |
| G07 SMOTE-Tomek (S24/S25 gates, then S26) | Controlled diagnostic only after G06; balanced mining BLOCKED | U09/U10; R09/R10 | Freeze versions/settings and approve bounded diagnostic; compare Table III, dtype, fractional values, factor-validity and cleaning counts. A valid binary transaction policy with justified category semantics is required before release to mining; author-exact claim additionally needs author handling evidence |
| G08 Apriori (S27) | READY WITH CONTROLLED ASSUMPTIONS on valid original transactions; BLOCKED on invalid synthetic output | U09/U11/U12/U19; R11/R12/R19; G06/G07 as applicable | Freeze library/search completeness, inclusive/strict policy, joint-count metric contract and population ID; validate count-based fixtures and resource limits. An unresampled run is a labeled descriptive comparator, not the balanced paper result |
| G09 CAR generation (S28) | READY WITH CONTROLLED ASSUMPTIONS after G08 | U12/U13/U14/U19; R12–R14/R19 | Approve compound-vs-single severity RHS families and filter order; validate disjoint sides, no LHS severity, exactly one RHS severity, denominator population, full precision and pre/post-lift counts |
| G10 Pruning and numerical comparisons (S29–S31) | READY WITH CONTROLLED ASSUMPTIONS after G09; exact-match certification BLOCKED | U15/U16/U17/U18 and upstream gaps; R15–R18 | Freeze deterministic comparator/ties; published-example fixture plus deletion trace; compare uncontested cells and both341/342 variants. Do not require inconsistent targets simultaneously or treat guide12030 as an original-paper total |

### What can be implemented next

**READY NOW:** current-file inventory/provenance hashing, then read-only schema/category/count profiling after manifest validation. Late-stage SMOTE/pruning uncertainties do not block these. Approval for this step authorizes neither activity yet.

**READY WITH CONTROLLED ASSUMPTIONS:** versioned canonicalization, event-based severity, independently reviewed mappings/vocabulary, unresampled valid-transaction Apriori, CAR families and deterministic pruning once their preceding gates and finite R proposals are frozen. A sampler diagnostic can investigate representation validity after the same prerequisites; it cannot release invalid output for mining. All such results must identify independent reconstruction and their source population.

**BLOCKED:** claiming original historical snapshot equality; author-exact category maps/132 vocabulary without evidence; mining fractional or factor-invalid SMOTE records; calling a categorical replacement sampler the authors' SMOTE-Tomek; simultaneously matching mutually inconsistent example metrics or certifying one definitive pruned aggregate. Blocked scientific claims cannot be promoted merely by owner approval of plausible settings.

### Promotion and regression rules

1. BLOCKED_PENDING_EVIDENCE becomes EVIDENCE_RESOLVED only when authenticated source material answers the entire issue and passes a traceable validation; record provenance and preserve old evidence.
2. An independent task may move from BLOCKED to READY WITH CONTROLLED ASSUMPTIONS when the protocol explicitly labels the deviation, fixes its behavior and alternatives, and defines falsifiable stage validation. This does not change an unknown author parameter into a fact.
3. READY WITH CONTROLLED ASSUMPTIONS becomes executable only after the STEP-07 freeze, upstream artifact validation, resource/dependency approval where needed, and scoped implementation authorization. Data-dependent category mapping is finalized during its approved stage from profiled categories, without reopening a general planning cycle.
4. READY NOW permits a scoped implementation proposal independent of late-stage uncertainties; it never waives raw immutability or provenance requirements. A schema mismatch, invalid representation, or missing upstream artifact moves the affected task back behind its gate.
5. Numerical disagreement is reported with population/filter lineage and bounded sensitivity, never repaired by parameter searching until published counts match.

S02 is complete for investigation/classification: 19 issues, four BLOCKED_PENDING_EVIDENCE, twelve RECONSTRUCTION_DECISION_PROPOSED, three NONBLOCKING_OPEN and zero wholly EVIDENCE_RESOLVED. Candidate sensitivity families are the finite R04–R15 proposals; R19 supplies a mathematical contract rather than an OR experiment. These are recorded in DECISION_LOG.md; no experiment was conducted here. Next and final remaining planning task: BDA-STEP-07 implementation protocol freeze. The guide's nominal S03 follows S02, but existing setup must be reconciled rather than reinstalled; later implementation starts at dependency-ready source auditing.
