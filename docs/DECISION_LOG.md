# Scientific Decision and Issue Register

Date: 16 November 2026. Created in STEP-04 / S01; visually checked in STEP-05 / V01; investigated and classified in STEP-06 / S02.
Primary evidence and page convention: [PAPER_ANALYSIS.md](PAPER_ANALYSIS.md).

## Status and authority

The original STEP-04/05 OPEN narratives below are retained as history. The single resolution-state field under each U heading and STEP-06 matrix govern current author-evidence classification. The appended STEP-07 freeze governs independent implementation policy/readiness; these are separate dimensions. No author parameter is inferred from a library default.
[P] denotes paper evidence; [U] denotes the open question; proposed investigations and requirements are [D].
Severity is an engineering assessment of downstream risk, not an author claim. BLOCKING prevents faithful dependent computation; IMPORTANT requires resolution or an explicitly approved, labeled reconstruction before affected comparisons; NONBLOCKING permits unrelated analysis but may still block an exact target.

STEP-06 executes S02 evidence investigation and classification. Earlier proposed investigations/resolution notes below are historical, not a claim that the same work remains unattempted. The appended source ledger records actual searches and access limits; no author contact, CSV parsing or experiment occurred.

Priority order for approved S02: U01/U03/U09/U13/U15 first; U04/U06/U08/U10 also gate core preprocessing/resampling. Keep U17/U18 as target-validation issues and U19 as an additional equation-interpretation gate. V01 is VERIFIED for local visual inspection. U01–U16 retain the guide identifiers; U17–U19 are additions, not renumbering.

## U01 — Original source snapshot

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): BLOCKED_PENDING_EVIDENCE.
- Severity: BLOCKING.
- [U] Description: Original source snapshot; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: II.A p2/28614 reports 2019–2024, 129033 items, 37 attributes; reference [13] p9 names MOT catalog.
- Why it matters: Unknown download date/resource revisions, row identity, scope and duplicate/exclusion rules can change every result.
- Affected downstream steps: S13–S17; S19–S31.
- [D] Possible resolution sources: Official resource histories, source metadata, author data/code.
- [D] Next investigation: Compare snapshot provenance and scope before assuming numerical equivalence; S15 profiling requires separate approval.
- Resolution applied: None; no author setting selected.

## U02 — Nine versus ten retained attributes

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): RECONSTRUCTION_DECISION_PROPOSED.
- Severity: BLOCKING.
- [U] Description: Nine versus ten retained attributes; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: II.B.1 p3 says 28 excluded and 10 retained from 37; Table II lists nine entries; III.A p5 mentions eight accident-related predictors.
- Why it matters: A fabricated tenth field or mistaken target inclusion changes vocabulary and rule search.
- Affected downstream steps: S16,S18–S21,S25–S31.
- [D] Possible resolution sources: Author schema, supplementary feature list, source dictionary.
- [D] Next investigation: Request exact retained/excluded fields and determine whether province or severity is counted.
- Resolution applied: None; no author setting selected.

## U03 — Complete recoding and grouping

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): BLOCKED_PENDING_EVIDENCE.
- Severity: BLOCKING.
- [U] Description: Complete recoding and grouping; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: II.B.2/Table II p3: location 63→25 and characteristics 92→30; vehicle/cause/road codes are examples.
- Why it matters: Different category membership changes feature prevalence and itemsets.
- Affected downstream steps: S18–S21,S25–S31.
- [D] Possible resolution sources: Original codebook, author mapping tables/scripts, official source field descriptions.
- [D] Next investigation: Prioritize full location/collision mappings; include complete vehicle/cause/road raw lookups; document explicit reconstruction limits if unavailable.
- Resolution applied: None; no author setting selected.

## U04 — Severity unit and priority

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): RECONSTRUCTION_DECISION_PROPOSED.
- Severity: BLOCKING.
- [U] Description: Severity unit and priority; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: II.B.2 p3 gives death>=1, serious, minor/no injury; Tables I/III say individuals affected.
- Why it matters: Person counts and accident transactions are not interchangeable; mixed outcomes require a class policy.
- Affected downstream steps: S16–S19,S25–S31.
- [D] Possible resolution sources: Official injury/death field definitions, author labeling code.
- [D] Next investigation: Determine observational unit, thresholds and precedence; do not treat guide fatal-first proposal as author fact.
- Resolution applied: None; no author setting selected.

## U05 — Time/date precision and boundaries

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): RECONSTRUCTION_DECISION_PROPOSED.
- Severity: IMPORTANT.
- [U] Description: Time/date precision and boundaries; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: Table II p3 uses minute-labelled bins including T1 00:00–03:00, T2 03:01–06:00, T8 ending 24:00; prose varies midnight descriptions.
- Why it matters: Seconds, rollover, timezone and date parsing can create gaps or shifts.
- Affected downstream steps: S16,S18–S21,S25–S31.
- [D] Possible resolution sources: Timestamp field metadata and author temporal mapping.
- [D] Next investigation: Specify source precision, calendar/timezone and all boundaries before temporal recoding.
- Resolution applied: None; no author setting selected.

## U06 — Missing/other handling

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): RECONSTRUCTION_DECISION_PROPOSED.
- Severity: BLOCKING.
- [U] Description: Missing/other handling; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: II.B.3 p4 removes NULL/meaningless other columns; Table II p3 explicitly lists weather OTH.
- Why it matters: Dropping columns differs from dropping records; unspecified other treatment changes denominator and vocabulary.
- Affected downstream steps: S18–S21,S25–S31.
- [D] Possible resolution sources: Author encoding/exclusion script; source missing-code dictionary.
- [D] Next investigation: Identify exact removed categories, row retention and whether weather OTH survives.
- Resolution applied: None; no author setting selected.

## U07 — Multi-vehicle and multi-cause policy

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): RECONSTRUCTION_DECISION_PROPOSED.
- Severity: IMPORTANT.
- [U] Description: Multi-vehicle and multi-cause policy; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: Table II p3 describes vehicles involved and a main cause, but provides no row/list aggregation rule.
- Why it matters: Exploding vehicle/cause values can multiply accidents and alter support.
- Affected downstream steps: S16,S18–S21,S25–S31.
- [D] Possible resolution sources: Source record schema and author aggregation code.
- [D] Next investigation: Determine whether fields are single/multi-valued and how one event becomes one transaction.
- Resolution applied: None; no author setting selected.

## U08 — 132 encoded attribute interpretation

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): BLOCKED_PENDING_EVIDENCE.
- Severity: BLOCKING.
- [U] Description: 132 encoded attribute interpretation; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: II.B.3 p4 reports 132 binary attributes after removing NULL/meaningless columns.
- Why it matters: Class inclusion, fitting scope and absent-category handling affect both sampling features and mining items.
- Affected downstream steps: S20–S21,S25–S31.
- [D] Possible resolution sources: Author encoded column list, encoding script, schema.
- [D] Next investigation: Obtain full vocabulary, severity inclusion and pooled/per-province fit policy.
- Resolution applied: None; no author setting selected.

## U09 — Synthetic fractional one-hot handling

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): BLOCKED_PENDING_EVIDENCE.
- Severity: BLOCKING.
- [U] Description: Synthetic fractional one-hot handling; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: II.B.3/II.C p4 combine binary encoding and SMOTE-Tomek; no conversion of synthetic indicators is documented.
- Why it matters: Fractional categorical indicators are not automatically valid boolean transactions; arbitrary rounding/boolean casting changes method.
- Affected downstream steps: S26–S31.
- [D] Possible resolution sources: Author resampling-to-Apriori code and retained balanced matrix.
- [D] Next investigation: Prioritize exact author representation; forbid silent rounding, positive-value casting, or replacement sampler as a claimed faithful method.
- Resolution applied: None; no author setting selected.

## U10 — Resampling implementation parameters

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): RECONSTRUCTION_DECISION_PROPOSED.
- Severity: BLOCKING.
- [U] Description: Resampling implementation parameters; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: II.C p4 names imbalanced-learn, SMOTE and Tomek cleaning; no version/seed/neighbors/sampling policy given.
- Why it matters: Class counts and synthetic observations depend on implementation and stochastic choices.
- Affected downstream steps: S24–S26,S30–S31.
- [D] Possible resolution sources: Author environment/configuration and sampling code.
- [D] Next investigation: Record version, random_state, neighbors, class strategy and Tomek cleaning policy; plan labeled sensitivity only if evidence is unavailable.
- Resolution applied: None; no author setting selected.

## U11 — Apriori implementation and search constraints

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): RECONSTRUCTION_DECISION_PROPOSED.
- Severity: IMPORTANT.
- [U] Description: Apriori implementation and search constraints; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: II.D.2 p5 names Apriori and itemset expansion; no library/version/max_len is stated.
- Why it matters: Library defaults or imposed length caps can change itemsets and rule counts.
- Affected downstream steps: S24,S27–S31.
- [D] Possible resolution sources: Author mining code and software requirements.
- [D] Next investigation: Determine library, version, maximum length, candidate constraints and support-count behavior.
- Resolution applied: None; no author setting selected.

## U12 — Strict versus inclusive threshold boundaries

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): RECONSTRUCTION_DECISION_PROPOSED.
- Severity: IMPORTANT.
- [U] Description: Strict versus inclusive threshold boundaries; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: II.D.2/.3 p5 use more-than/exceeding wording, while III.A uses minimum support/confidence values.
- Why it matters: Boundary-equal candidates may be included or excluded by different implementations.
- Affected downstream steps: S24,S27–S31.
- [D] Possible resolution sources: Author filtering code; library behavior matched to exact version.
- [D] Next investigation: Establish > versus >= for both support/confidence; preserve count rounding policy.
- Resolution applied: None; no author setting selected.

## U13 — Class-rule RHS interpretation

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): RECONSTRUCTION_DECISION_PROPOSED.
- Severity: BLOCKING.
- [U] Description: Class-rule RHS interpretation; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: II.D.3 p5 requires severity in RHS; Tables VI/VII p7 include FATAL,HIG and CLE,MAJOR; pruning example p5 has compound RHS.
- Why it matters: Severity-only filtering cannot reproduce all published examples; RHS support affects confidence/lift and pruning.
- Affected downstream steps: S24,S28–S31.
- [D] Possible resolution sources: Author CAR generation/filtering code, full raw rule output.
- [D] Next investigation: Prioritize whether RHS must contain severity or equal severity; clarify antecedent severity restriction and deduplication.
- Resolution applied: None; no author setting selected.

## U14 — Lift filtering execution

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): RECONSTRUCTION_DECISION_PROPOSED.
- Severity: IMPORTANT.
- [U] Description: Lift filtering execution; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: II.D.4 p5 describes lift>1 as positive and interesting, without a complete executable selection protocol.
- Why it matters: Whether filtering is applied before/after pruning changes retained counts.
- Affected downstream steps: S24,S28–S31.
- [D] Possible resolution sources: Author filter/order script and raw/pruned outputs.
- [D] Next investigation: Determine threshold strictness, stage/order and role in tie handling; do not infer enforcement from examples alone.
- Resolution applied: None; no author setting selected.

## U15 — Pruning comparator and ties

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): RECONSTRUCTION_DECISION_PROPOSED.
- Severity: BLOCKING.
- [U] Description: Pruning comparator and ties; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: II.D.5 p5 sorts confidence then antecedent/consequent; same-antecedent consequent-superset example keeps higher lift (3.24 vs2.90) at confidence0.89.
- Why it matters: Subset direction, equality, lift ties and iteration order determine removed rules.
- Affected downstream steps: S24,S29–S31.
- [D] Possible resolution sources: Author pruning implementation; example/full trace; cited methodological sources.
- [D] Next investigation: Prioritize formal comparator, traversal and deterministic ties; preserve alternative interpretations if unresolved.
- Resolution applied: None; no author setting selected.

## U16 — Underlying figure data and Table IV counting unit

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): NONBLOCKING_OPEN.
- Severity: NONBLOCKING.
- [U] Description: Underlying figure data and Table IV counting unit; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: STEP-05 visually read Figures 2/3 axes and legends, but their bars have no value labels. All sixteen Figure 4 point labels are now recorded in PAPER_ANALYSIS.md section 9. Table IV caption says attributes while prose says LHS combinations.
- Why it matters: Rule counts must not be confused with attribute counts or guessed plot values.
- Affected downstream steps: S23,S30–S31;S42.
- [D] Possible resolution sources: Rendered figures, author plot tables/code.
- [D] Next investigation: Retrieve exact Figures 2/3 source series and clarify Table IV unit and small vehicle labels/codebook. Figure 4 visible point transcription is complete. Nonblocking for methodology inventory; blocking exact unlabeled-bar reproduction.
- Resolution applied: None; no author setting selected.

## U17 — Conflicting reported rule-count targets

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): NONBLOCKING_OPEN.
- Severity: IMPORTANT.
- [U] Description: Conflicting reported rule-count targets; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: III.B.2 p6 gives Bangkok MAJOR pruned=341; IV p8 gives342. Guide total12030 differs from the sum12531 of its own Results-based cells.
- Why it matters: There is no single uncontested aggregate/pruned target to match.
- Affected downstream steps: S23,S31,S44.
- [D] Possible resolution sources: Rendered source pages, author correction/erratum or full rule sets.
- [D] Next investigation: Retain 341 and342, show derived totals12531/12532 and request clarification; never force outputs to guide12030.
- Resolution applied: None; no author setting selected.

## U18 — Internal example-rule/prose consistency

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): NONBLOCKING_OPEN.
- Severity: IMPORTANT.
- [U] Description: Internal example-rule/prose consistency; author method or target is not sufficiently established for faithful dependent work.
- [P] Evidence: Table V.2 p6 is an antecedent superset of V.1 but has larger support for the same FATAL RHS. VI.10 p7 implies a different single-MINOR class prevalence. III.B.2 refers to IV instead of VI; Chonburi prose conflicts with table tokens.
- Why it matters: Contradictions may reflect extraction, reporting, or differing populations; they cannot serve as mutually consistent exact-match tests without clarification.
- Affected downstream steps: S23,S28–S31.
- [D] Possible resolution sources: Rendered tables; author unrounded metrics and run/population IDs.
- [D] Next investigation: STEP-05 visually certified all thirty example rows and observed the same inconsistencies. Further metric/population clarification belongs to approved S02; do not alter the printed numbers.
- Resolution applied: None; no author setting selected.

### STEP-05 target verification and issue-ID crosswalk

U17 and U18 remain OPEN. Local p6/28618 III.B.2 visibly gives Bangkok MAJOR=341; local p8/28620 Conclusion visibly gives342. The nine Results cells sum to12531, or12532 with the Conclusion variant. All nine local pages were viewed; 12030/12,030 was not found as an original-paper aggregate. The guide's12030 is unsupported by the visible paper and arithmetically inconsistent with the guide's own listed cells. This is a verified documentation discrepancy, not an authoritative choice between341/342.

The STEP-05 request uses U18 for the Bangkok count conflict. To preserve existing identifiers, that request maps to the Bangkok subissue already in U17. U18 continues to track example-rule/prose inconsistencies and cross-references U17. No issue was silently renumbered.

## U19 — Literal support equation record-set union

- Historical status at STEP-05: OPEN.
- Resolution state (STEP-06): RECONSTRUCTION_DECISION_PROPOSED.
- Severity: BLOCKING for faithful metric implementation.
- [P] Evidence: local equation (1), p5/28617, visibly expands support(A union B) using the cardinality of the UNION of the set of records containing A and the set containing B, divided by total records. Equations (2)/(3) use support(A union B) over support(A), and over support(A)*support(B), respectively.
- [U] Description: union of record sets counts A OR B, whereas support of the combined itemset normally counts A AND B. The guide uses the latter. The visible expanded numerator and the intended common-itemset meaning therefore conflict.
- Why it matters: literal OR support changes frequencies and confidence/lift, and can contradict conditional-probability semantics.
- Affected downstream steps: S22,S24,S27–S31 and shared metric consumers.
- [D] Possible resolution sources: author equations/code or an authoritative correction; approved scientific interpretation with explicit deviation if unavailable.
- [D] Next investigation: seek intended count semantics in approved S02; preserve literal and coherent interpretations; do not silently substitute the standard equation.
- Resolution applied: None. Rendering resolves visibility, not mathematical intent.

## V01 — Local-paper and visual evidence certification

- Status: VERIFIED in BDA-STEP-05, 16 November 2026.
- Scope: visual inspection of Tables I–VII, Figures 1–4, equations (1)–(3), and relevant conflicting counts in the actual local PDF.
- Evidence: all nine source pages rendered using existing Windows.Data.Pdf through PowerShell and viewed with the image tool. Local PDF SHA-256 matches the recorded fingerprint. Source locations and full observation ledger appear in PAPER_ANALYSIS.md section9 and the STEP-05 log.
- Resolution: existing Windows Runtime rendering overcame the missing Linux readers; no package installation, PDF redownload, or source alteration.
- Limit: Figures 2/3 provide no exact labeled bar values; those data questions remain U16. Equation (1)'s meaning remains U19. V01 certifies inspection, not completeness of author settings, mathematical consistency, empirical reproduction, or publisher/local byte identity.
- S01 disposition: VERIFIED for the bounded methodology/evidence specification after visual review; computational matrix gates remain PARTIAL/BLOCKED.
- Temporary images: /tmp/bda-step-05-visual/page-1.png through page-9.png; transient viewing aids, not permanent repository evidence artifacts.

## Proposed engineering decisions (not adopted author settings)

| ID | [D] proposal | Rationale and limit |
|---|---|---|
| D01 | Preserve immutable originals and versioned provenance/population IDs | Makes original vs balanced metrics distinguishable; no source manifest created here |
| D02 | Maintain strict and compound-RHS alternatives until U13 resolves | Prevents silently discarding published examples; no rule generator implemented |
| D03 | Require explicit undefined-denominator policy | Avoids reporting undefined confidence/lift as zero; no algorithm run |
| D04 | Preserve contradictory targets with source locations | Avoids tuning outputs to incorrect total12030 or silently choosing341/342 |
| D05 | Keep reproduction and Spark extension logically separate | Spark/stability/held-out tests are extension design, not reported original methodology |

## Dependency and approval policy

[PAPER_ANALYSIS.md section7](PAPER_ANALYSIS.md#7-dependency-map-and-permissible-independent-work) maps gates for normalization, severity, one-hot, SMOTE-Tomek, Apriori, rule generation, pruning and comparison.

Documentation of an issue is not its resolution. Provenance/schema inspection can proceed independently of mining ambiguities when approved; unknown mappings, invalid synthetic transactions, or arbitrary pruning must block dependent faithful-computation claims. Sensitivity analyses require separate approval and explicit labeling. No author email has been sent by this step.

## STEP-06 / S02 — Evidence investigation and current classification

Date accessed: 16 November 2026. S02 completion means evidence and downstream gates are classified; it does not mean every missing author detail has been recovered. No proposed scenario is frozen or executed until STEP-07 and the relevant implementation authorization.

### Evidence ledger

Source IDs below are local document identifiers, not external tool reference IDs.

| ID | Primary source and inspected location | Actual finding and limitation |
|---|---|---|
| P | [Original publisher paper](https://etasr.com/index.php/ETASR/article/download/12933/5771), local visual evidence retained in STEP-05, pp3–8 | Existing transcription/contradictions retained; the whole visual audit was not repeated |
| G | Local MASTER_IMPLEMENTATION_GUIDE.md Part2, S01/S02 and dependency specification | Separates author facts, proposals and unresolved issues; no new author evidence |
| D1 | [Official MOT catalog](https://datagov.mot.go.th/en/dataset/roadaccident), resources and Additional Info | Event-record data covering highways/rural roads/expressways; annual resources include BE2562–2567 (CE2019–2024) and later years. The page has newer metadata; not an archive of the authors' snapshot |
| D2 | [Official data dictionary PDF](https://datagov.mot.go.th/dataset/7e077ffd-dc4f-4dc6-a71c-0813726f3c12/resource/cc678752-8cd8-49f4-8e18-52d30a9c0242/download/data-dictionary.pdf), extracted field entries | Distinguishes accident/report dates, TRAMS ACC_CODE, province, first-vehicle field, vehicle counts and death/serious/minor person counts. It is a field dictionary with examples, not the authors' full grouping map |
| D3 | [2019 CSV resource metadata](https://datagov.mot.go.th/en/dataset/roadaccident/resource/4d919e5b-aa06-4fe4-8a13-5571747a1254), Additional Information | Created March4,2021; Last updated May26,2026. Resource timestamp is not proof of changed bytes, nor the paper snapshot |
| D4 | [2024 CSV resource metadata/dictionary](https://datagov.mot.go.th/en/dataset/roadaccident/resource/83e9fae0-5f33-45e7-9a6d-6d5ad2060a08), field list and dates | Lists first vehicle and per-type counts separately; death/serious/minor fields are counts. Contains slash-combined private/public-car labels and numeric-typed date/time metadata. Shows Last updated date Dec31,2024 separately from resource Last updated Jul15,2025. This does not validate local file schemas |
| A1 | [Publisher article landing page](https://etasr.com/index.php/ETASR/article/view/12933), download list | Accessible page exposed PDF, without an accompanying code/mapping supplement |
| A2 | [Kuptabut institutional page](https://com.snru.ac.th/topics/9516) and [Songleknok institutional page](https://com.snru.ac.th/topics/9535) | List the publication; inspected pages did not yield a reproduction repository or parameter supplement |
| L1 | [SMOTETomek API](https://imbalanced-learn.org/stable/references/generated/imblearn.combine.SMOTETomek.html), parameters/notes | Consulted docs display0.14.2: auto strategy, random_state=None, default SMOTE and TomekLinks(all); supports multiclass. These are current reference behavior, not known 2025 settings |
| L2 | [SMOTE API](https://imbalanced-learn.org/stable/references/generated/imblearn.over_sampling.SMOTE.html), signature | Current default k_neighbors=5; no evidence authors used it |
| L3 | [Official sampling guide](https://imbalanced-learn.org/stable/over_sampling.html?highlight=smote), sample generation/categorical variants | Numerical interpolation differs from categorical sampling; SMOTEN is described for all-categorical inputs. Changing sampler is a method variation, not faithful SMOTE-Tomek |
| L4 | [Official SMOTE source](https://github.com/scikit-learn-contrib/imbalanced-learn/blob/af1b5b7/imblearn/over_sampling/_smote/base.py), BaseSMOTE._generate_samples | Code computes neighbor interpolation then casts to X.dtype. Thus input dtype matters; absence of fractions alone cannot establish valid categorical observations. This inspected revision is not the unknown author version |
| L5 | [Apriori documentation](https://rasbt.github.io/mlxtend/user_guide/frequent_patterns/apriori/), API | Requires0/1 or bool; max_len=None explores all eligible lengths; low_memory offers a resource tradeoff. No author library identity established |
| L6 | [Frequent-pattern API](https://rasbt.github.io/mlxtend/api_subpackages/mlxtend.frequent_patterns/), Apriori/association_rules | Displayed version0.24.0; support and rule thresholds are inclusive in documented outputs. This supplies a candidate implementation contract, not author provenance |
| L7 | [Rule-metric definitions](https://rasbt.github.io/mlxtend/user_guide/frequent_patterns/association_rules/), support/confidence/lift | Combined-itemset support uses co-occurrence; conditional confidence and lift follow from it. Supports the proposed coherent interpretation of U19 |
| L8 | [TomekLinks API](https://imbalanced-learn.org/stable/references/generated/imblearn.under_sampling.TomekLinks.html), signature/strategy | Standalone auto means not-minority; do not confuse it with SMOTETomek's default all cleaning |

Search/access record: searched exact title and author names with code/github/supplementary terms, including “Kuptabut Songleknok 12933 code github supplementary”, “Suthasinee Kuptabut association code”, and “Sutisa Songleknok github”. No authenticated author code, complete maps, exact snapshot, or parameter supplement was located in the inspected results/pages. This bounded negative result does not prove nonexistence. Unrelated student repositories were excluded as evidence of author settings. The root MOT page initially timed out and CKAN API access failed; the English catalog and two resource metadata pages were readable. No annual CSV was downloaded or parsed. Dictionary extraction is textual and translations are working interpretations; do not equate every metadata type with a parsed CSV type.

### Resolution matrix and confidence

Exactly one of the four requested states is assigned per issue. Confidence assesses the stated interpretation, not the probability of recovering author settings. None is EVIDENCE_RESOLVED in its entirety: current sources resolve subfacts but not all original-author choices.

| Issue | Current resolution state | Evidence and conclusion | Confidence | Affected stage / required validation | Consequence for exact reproduction |
|---|---|---|---|---|---|
| U01 | BLOCKED_PENDING_EVIDENCE | P II.A p2; D1,D3,D4: event scope supported, exact historical bytes unavailable | High scope; low snapshot identity | Inventory/profile may proceed; later reconcile years/IDs/row exclusions and Table I | Exact data reproduction unestablished |
| U02 | RECONSTRUCTION_DECISION_PROPOSED | P Table II p3: nine entries and37−28=9, but prose says10; R02 proposes nine listed factors | High documented contradiction; medium intended field count | Attribute/vocabulary audit; retain excluded-field reasons | Do not claim tenth field resolved |
| U03 | BLOCKED_PENDING_EVIDENCE | P II.B.2/Table II p3 plus D2: examples do not supply63→25/92→30 membership | High gap; low author map | Mapping gate; obtain complete map or approve versioned independent mapping after profiling | Exact grouping blocked |
| U04 | RECONSTRUCTION_DECISION_PROPOSED | P p3 and D2,D4 support distinct event and casualty concepts; R04 proposes event priority | High count-field meaning; medium author semantics | Severity; count all mixed/unknown/negative cases and compare Table I | Author person/event interpretation remains unknown |
| U05 | RECONSTRUCTION_DECISION_PROPOSED | P Table II; D2 distinguishes dates; no seconds policy; R05 defines minute policy | Medium | Temporal mapping boundary fixtures and source precision audit | Seconds/calendar interpretation labeled reconstruction |
| U06 | RECONSTRUCTION_DECISION_PROPOSED | P p4 removes NULL/other columns, not a specified row filter; R06 avoids silent row loss | Medium | Missing-value audit and denominator ledger | Author missing/OTH choices unknown |
| U07 | RECONSTRUCTION_DECISION_PROPOSED | D4 has first-vehicle field plus separate counts; R07 proposes first-field primary vs presence sensitivity | High structural evidence; medium policy | Schema/mapping: one event/transaction; no blind slash split | Multi-vehicle author rule remains unknown |
| U08 | BLOCKED_PENDING_EVIDENCE | P p4 reports132; no author column list recovered; R08 records observed dimensions separately | High gap | One-hot; recover vocabulary or approve derived schema, never pad to132 | Exact author132 representation blocked |
| U09 | BLOCKED_PENDING_EVIDENCE | P p4; L3/L4/L5: interpolation/dtype and categorical validity unresolved | High incompatibility risk; low author handling | SMOTE-to-Apriori gate needs both binary and factor-validity audits | Faithful balanced mining blocked; no silent rounding/casting |
| U10 | RECONSTRUCTION_DECISION_PROPOSED | P p4 omits settings; L1/L2/L8 explain current behavior; R10 is explicitly new | High library facts; low author identity | Sampling: pinned release, explicit seed/neighbors/cleaning, compare Table III | Reproducible independent run, not original seed/version |
| U11 | RECONSTRUCTION_DECISION_PROPOSED | P p5 Apriori only; L5/L6 provide candidate contract; R11 proposes mlxtend | High candidate contract; low author library | Mining: toy parity, count support, complete search or declared incomplete run | Library substitution labeled |
| U12 | RECONSTRUCTION_DECISION_PROPOSED | P p5 strict wording vs L6 inclusive output; R12 tests both | Medium | Threshold-equality fixtures; exact count filters after candidate generation | Boundary convention not author-resolved |
| U13 | RECONSTRUCTION_DECISION_PROPOSED | P p5 example and Tables VI/VII p7 prove compound RHS appears; full rule filter absent | High compound evidence; medium full policy | CAR family/disjointness checks under R13 | Severity-only cannot explain all examples; compare families |
| U14 | RECONSTRUCTION_DECISION_PROPOSED | P II.D.4 p5 interprets lift>1; no complete execution order; R14 | Medium | Save pre/post lift counts with reason tags | Exact stage/order unknown |
| U15 | RECONSTRUCTION_DECISION_PROPOSED | P II.D.5 p5 same-antecedent/superset example; comparator/ties absent; R15 | Medium direction; low full author procedure | Pruning fixture, deterministic ties, removal trace | Independent comparator cannot certify exact counts |
| U16 | NONBLOCKING_OPEN | STEP-05/P figs2–4/Table IV; Fig4 labels known, unlabeled bars/unit remain | High visibility limits | Plot comparison only; report no exact unlabeled points | Does not block inventory, profiling or ordinary metrics |
| U17 | NONBLOCKING_OPEN | STEP-05/P pp6,8 and G:341/342; sums12531/12532 vs guide12030 | High discrepancy; unknown correction | Compare both variants without choosing by output fit | No single uncontested aggregate target |
| U18 | NONBLOCKING_OPEN | P Tables V/VI pp6–7 contain incompatible supports/prevalence under common-N assumption | High arithmetic; unknown reporting cause | Mark inconsistent target rows, retain published values | Blocks assertion all sample metrics can match together, not all implementation |
| U19 | RECONSTRUCTION_DECISION_PROPOSED | P eq1 p5 vs prose co-occurrence and L7; R19 proposes joint counts, with conflict retained | High mathematical coherence; unknown author code | Metric fixture: joint count bounded by each marginal; conf<=1 | Operational interpretation requires explicit freeze, not a silent printed correction |

### Controlled reconstruction proposals for STEP-07

All R choices below are [D] PROPOSED and unexecuted. They are a finite decision package for the second/final planning task, not grounds to begin another general planning cycle. Stage-specific data checks remain implementation validation, not an excuse to repeat S01/S02.

- R01: fingerprint existing six files as the present source version; record official resource links and unknown historical download fields honestly. Do not redownload to force129033 or treat current catalog timestamps as original byte identity.
- R02: use the eight listed predictors plus separate severity label; region/year/event identifiers remain provenance, not extra accident predictors. Log the ten-versus-nine contradiction.
- R03: profile raw categories first; construct an independently reviewed, explicit mapping only if author membership tables remain unavailable. Preserve unmatched categories. Do not merge labels solely to reach25/30 or132. Such a version is an independent reconstruction, not author-equivalent.
- R04: one source accident/event transaction; FATAL if deaths>0, otherwise MAJOR if serious>0, otherwise MINOR only when available outcome counts support minor/no injury. Missing/negative/inconsistent outcomes are quarantined from labeled analysis with reason/count reports, not silently zero-filled. The proposed primary policy requires all three outcome counts observed and nonnegative; otherwise quarantine from labeled analysis. Compare a complete-outcome, mixed-severity-excluded subset as a bounded sensitivity to event-priority semantics. Field availability must first be checked against the actual schema; compare exclusions explicitly.
- R05: distinguish occurrence from report timestamps. Propose displayed-minute bins0–180,181–360,...,1261–1439 with24:00 represented by a separately audited rollover convention. Preserve seconds; if present, explicitly floor to minute for the primary minute-resolution interpretation and compare exact-second boundary allocation in a labeled sensitivity. Never silently guess calendar/timezone or parse a malformed date.
- R06: preserve raw rows and original categories in canonical data. Missing predictors contribute no ordinary category token in the paper-style view; retain explicit missing flags in audit metadata. Preserve a meaningful OTH token in the primary independent vocabulary, and compare an exclude-other variant; this is not evidence of author policy.
- R07: first-vehicle field for primary independent analysis, preserving its literal category; compare presence of each type with positive counts as a separate multi-valued variant. Cause remains the source field unless its semantics justify alternatives. A slash-combined label is not automatically a list; do not split it without field evidence.
- R08: exclude severity from sampling X, retain y separately, append exactly one severity item only for mining. Freeze a common semantic vocabulary, report actual dimension both without/with class columns, and compare to132; do not fabricate absent categories.
- R09: no mainline fractional/invalid synthetic transaction mining. First authorize a small representation audit after mappings and sampler settings are frozen. Record dtype before/after, fractions, per-factor one-hot sums, impossible/multiple/empty categories, and class-label leakage. Binary output alone is insufficient: integer truncation can erase categories. Unresampled Apriori is a descriptive comparator, not the original balanced method. SMOTEN plus explicit Tomek cleaning, or duplication-based balancing, are optional independent sensitivity methods only; no replacement or projection is adopted as author SMOTE.
- R10: proposed independent sampler reference uses explicit float64 X (exposes interpolation rather than hiding it), separate y, per-province sampling, auto strategy, k_neighbors=5, seed42 and TomekLinks(all). Candidate sensitivity is seeds0/1/2 at k5 and seed42 at k3, not an unbounded grid. Version must be reviewed/pinned in STEP-07 without assuming installed packages. These choices are engineering seeds/default-inspired settings, not recovered authors' values; no seed fitting to Table III. U09 still gates downstream mining.
- R11: propose reviewed/pinned mlxtend Apriori with max_len=None; low-memory mode may be used without changing the mathematical target. Abort and report incomplete work if resource limits are exceeded; no silent max-length cap.
- R12: primary independent support/confidence comparisons >=; strict > sensitivity reuses sufficiently inclusive candidates and count-based threshold checks. Support at s means n>=ceil(s*N); strict support means n> s*N with controlled rational arithmetic. Confidence compares n_joint with c*n_A. Freeze numeric precision and never filter rounded displayed metrics.
- R13: primary paper-like candidate family requires nonempty disjoint sides, exactly one severity item in RHS, no severity in LHS, while permitting extra nonseverity RHS items. Compare a strict single-severity-only RHS variant. Canonicalize/deduplicate sides without losing original tokens. This is justified by examples, not proof of the authors' full enumeration.
- R14: primary proposal computes all raw CAR metrics, records pre/post lift counts, then applies lift>1 before pruning; sensitivity retains all eligible lift values with flags. “Raw” target comparisons must name which filter stage they refer to.
- R15: proposed baseline compares rules with identical antecedents; a strict consequent superset may dominate only with confidence no lower and lift no lower, at least one strict improvement (strict superset counts as improvement), using full precision. Resolve chains against a fixed complete candidate set, retain incomparable rules, and break output-order ties by confidence desc, lift desc, RHS length desc, then lexical tokens. This conservative interpretation reproduces the published pruning example but is not an author-certified algorithm. Sensitivity: require strictly higher lift, or permit superset dominance without lift. Never tune deletion rules to match totals.
- R16–R18: compare all uncontested cells and both341/342 variants; label aggregate arithmetic as derived. Preserve contradictory example rows and disclose non-comparability instead of repairing targets. Exact bar data are optional to early work.
- R19: use joint itemset support n(A and B)/N; confidence n_joint/n_A; lift n_joint*N/(n_A*n_B), with explicit undefined cases. In a hypothetical ten-record counterexample with n_A=4,n_B=5,n_joint=2, record-set OR gives7/10 and confidence7/4>1, whereas joint support gives2/10 and confidence1/2. This is mathematical reasoning, not a dataset experiment. The literal printed record-set union is rejected as an operational support definition in the proposed independent scenario, while the source conflict remains recorded. No author code behavior is inferred.

### Claim policy and closed-loop completion

Author-exact execution is a separate claim from an independent, transparent reconstruction. Missing snapshot/maps/vocabulary/synthetic handling prevent the former; they need not prevent initial source auditing or an explicitly approved independent analysis. No issue becomes EVIDENCE_RESOLVED merely because STEP-07 accepts an R proposal. Approval changes implementation readiness, not historical truth.

Required per-stage gates and exact promotion criteria are in PAPER_ANALYSIS.md section10. S02 is complete as a bounded investigation/classification task. Next: BDA-STEP-07 implementation protocol freeze, then authorized implementation starting with source inventory/hashing and CSV profiling. Do not insert another general methodology planning task. Requests for author evidence may remain documented and unsent; execution need not wait for an author reply before independent early auditing.


### Specific author questions — draft only, not sent

1. Which dated TRAMS export/resource revisions produced129033 national and24037 selected records, and what duplicate/exclusion rules were applied? Can a source manifest or row-ID list be supplied?
2. What is the tenth retained attribute, if any, and can the complete63→25 location and92→30 collision lookup tables, vehicle/cause grouping tables and132-column encoded vocabulary (including/excluding class) be supplied?
3. Does one observation mean an accident or an injured person? Which fields and precedence handle mixed casualties, no injury, unknown/other values, multiple vehicles/causes, and time seconds/24:00?
4. Which package versions, X dtype, seed, neighbor count, sampling strategy, Tomek cleaning classes and per-province call sequence were used? How were fractional or category-invalid synthetic one-hot rows converted to Apriori transactions?
5. Which Apriori implementation/max length, strict/inclusive comparisons, severity RHS restrictions, lift filtering stage and deterministic pruning comparator/ties were used? Can raw/pruned rule exports and plot data be supplied?
6. Is equation (1)'s record-set union a notation error for joint occurrence? Which Bangkok MAJOR count is authoritative (341 or342), and how should the inconsistent Table V/VI metrics and guide aggregate be interpreted?

These questions satisfy the S02 requirement to draft targeted requests; they confer no authorization to contact authors and do not make early source auditing dependent on a reply.


## STEP-07 — Final independent protocol decisions

Date: 16 November 2026. The owner authorized final protocol definition, not code, package installation or experiments. [IMPLEMENTATION_PROTOCOL.md](IMPLEMENTATION_PROTOCOL.md) is the frozen `paper-reconstruction-v1` execution contract. Earlier R01–R19 proposals and source evidence are preserved as history; F01–F10 select/clarify independent behavior where proposals conflicted or were incomplete. The protocol's numbered F sections are authoritative for independent implementation. Data-dependent schema/mapping entries must be supported by actual STEP-09 profiling, not invented during this freeze.

| Final decision | Issues / evidence | Frozen independent behavior and reason | Validation / remaining limit |
|---|---|---|---|
| F01 | U01; MOT metadata D1–D4, guide S14–S16 | Existing six-file snapshot; streaming hashes, stable content ID, strict parsing/provenance, no blind deduplication | Hash/schema/identity checks at STEP-08–10; historical author bytes remain unknown |
| F02 | U02/U03/U06/U07; Table II p3, D2/D4 | Eight predictors plus separate class; missing masks, retain meaningful OTH, first-vehicle primary; lossless identity fallback for uncovered categories | Explicit complete lookup and semantic audit; no invented25/30 groups or author abbreviation; grouped-author equivalence remains blocked |
| F03 | U05; Table II p3 | Minute-floor boundaries; explicit24:00 stays T8/source-day month with separately normalized timestamp; seconds alternative registered | Boundary/rollover fixtures, actual format/calendar evidence; author seconds policy unknown |
| F04 | U04/U06; paper p3, official casualty fields | Event priority death→serious→minor/no injury, complete nonnegative integer outcome fields; mixed-case exclusion sensitivity | Table I and exclusions audit; strict completeness is independently chosen, not recovered author handling |
| F05 | U08/U09; paper p4, guide S20/S21 | Common original descriptive vocabulary, separate X/y, append class only for mining; actual dimensions and factor masks | View parity and no leakage;132 author vocabulary unknown; future extension frequency-derived fitting discovery-only |
| F06 | U09/U10; paper p4, current/selected-release library evidence | Explicit seed42/k5/auto/Tomek-all/float64, per-province diagnostic; no fractional or factor-invalid mining and no silent rounding | Version/API and staged/composite fixtures, Table III and full value/semantic audit; selected releases remain runtime-unverified; U09 gate retained |
| F07 | U11/U12; Apriori reference, release metadata, paper p5 | Target mlxtend0.23.4 full length/low-memory search; inclusive rational support/confidence; strict sensitivity | Manual itemsets and threshold equality fixtures, complete search/resource guard; author library unknown |
| F08 | U13/U14/U19; p5 equations/CAR/pruning example, Tables VI/VII | Compound RHS primary, class-only alternative, joint metrics, strict lift>1 before pruning with raw pre/post counts | Count/denominator fixtures and OR counterexample; printed equation conflict retained, no author-code claim |
| F09 | U15; p5 same-LHS consequent-superset example | Fixed-set superset dominance with nondecreasing confidence/lift and deterministic ties; strict-lift alternative | Published example plus duplicates/ties/incomparables/chains; not author-certified comparator |
| F10 | U16/U17/U18; STEP-05 verified ledger | Preserve all printed cells/precision, conflicting341/342, derived12531/12532 and unsupported guide12030; two Table IV candidate units explicitly reported | Rule identity/display-rounding checks; no invented plot points or mutually inconsistent exact-match demands |

Implementation settings are frozen as independent choices, not accepted author facts. U01–U19 states stay exactly as in STEP-06: four BLOCKED_PENDING_EVIDENCE, twelve RECONSTRUCTION_DECISION_PROPOSED, three NONBLOCKING_OPEN, zero wholly EVIDENCE_RESOLVED. In particular, “PROPOSED” remains the historical author-evidence classification; selected independent behavior is now FROZEN under F01–F10. Owner approval of this preparation does not resolve original-author uncertainty.

New primary-source compatibility review (16 November 2026): release metadata/source for pandas2.2.3, pyarrow19.0.1, sklearn1.6.1, imbalanced-learn0.14.0, mlxtend0.23.4, matplotlib3.10.1, PyYAML6.0.2, pytest8.3.5 and SciPy1.15.2. Exact URLs and declared bounds are in protocol section7. These are future candidate pins; installed runtime compatibility and a transitive lock are not verified. Several mlxtend tagged-source URLs failed, so the actual0.23.4 PyPI JSON dependency metadata was used; its missing Requires-Python bound requires a Python3.12 API/import fixture. No dependency, environment config or lock was changed.

The finite V1–V10 variants, resource stops and gate-failure route are frozen in the protocol. Lossless independent mappings, date conventions and pruning definition can be implemented/tested within their scoped tickets without a new general planning round. Unsupported author-exact/synthetic-validity claims remain blocked. Next is implementation BDA-STEP-08 after explicit authorization; no author email was sent.

## BDA-STEP-10 / S16 — Evidence-backed source preservation and identity status

Date: 17 November 2026. This entry records observed source facts and the implementation boundary; it does not resolve the original-paper snapshot or event semantics.

- **Verified source evidence:** The six manifest-fingerprinted files yielded 149,906 parsed records. Canonical ingestion retained and read back all 149,906, with zero field-width rejections. All 21,052 rows with every 2019 field empty were retained and quality-flagged. The national row total is 20,873 above the paper's reported 129,033; no row was removed to force a match.
- **Verified identifier evidence:** `ACC_CODE` is absent from the 2019 schema. It is populated and unique per row in 2020–2022 and 2024. In 2023, 1,641 ID groups repeat across 1,702 excess rows; every repeated-ID group contains distinct raw row content. No cross-year repeated ID was observed.
- **Decision consistent with F01:** Preserve all records. Neither repeated `ACC_CODE` values nor repeated feature signatures prove duplicated events; no deduplication is performed. `source_row_id` is the stable provenance key and is not represented as an accident ID.
- **Still open:** Whether 2019 empty records are outside the intended event population; why 2023 identifiers repeat across distinct raw rows; whether local source bytes and event scope match the authors' historical snapshot; and whether the 2019 `รถคันที่ 1` field is semantically equivalent to `รถคันที่1` in later years. S17 provincial target comparison must surface these limitations. No exact paper population or event-level equivalence is claimed.
- **Evidence locations:** Versioned canonical `artifact_manifest.json`, `quality_report.json`, and `event_identity_audit.json` under the ignored `data/canonical/` artifact path documented in [PROGRESS.md](PROGRESS.md); schema mappings in [data_schema.yaml](../configs/data_schema.yaml); full mapping and limitations in [DATA_DICTIONARY.md](DATA_DICTIONARY.md) and the [S16 implementation log](implementation_logs/BDA-STEP-10_CANONICAL_INGESTION.md).

## BDA-STEP-11 / S17–S25 — Independent preprocessing evidence (17 November 2026)

This entry records implementation observations and the bounded reconstruction policy; it does not change the STEP-06 U01–U19 resolution states or certify author equivalence.

- **S17 exact-label province selection:** `กรุงเทพมหานคร`, `ชลบุรี`, and `นครราชสีมา` map to stable region IDs without aliases. Selected source records: Bangkok 11,618; Chonburi 6,808; Nakhon Ratchasima 5,436; total 23,862. Paper Table I reports 24,037 people, a different unit. The local-source total is not subtracted from or treated as the published individual count. The local people-count comparison is partial for MAJOR/MINOR because 2019 subtype fields are absent. This supports no source-snapshot equivalence (U01) or severity-unit resolution (U04).
- **S18–S20 independent maps and categories:** Preserve unsupported location (U03), collision (U03), cause, vehicle, and weather categories through exact-value identity tokens; apply only observed limited direct maps. Do not assert the paper's 63→25 or 92→30 group maps. 2019 road type and the `รถคันที่ 1` / `รถคันที่1` equivalence remain unresolved. Therefore U03 stays BLOCKED_PENDING_EVIDENCE, not resolved by this implementation.
- **S19 record-level severity proposal in use:** Parse all three casualty counts strictly as nonnegative integer strings; require completeness and apply priority fatal > serious > minor for the independent class label. Retain count dimensions and mixed-outcome flags. Of 23,862 selected records, 20,632 were classifiable; 3,230 2019 records remain unclassified because two source fields are absent. This operationalized a controlled reconstruction decision but does not resolve the paper's event/person target semantics (U04) or missing/other policy in general (U06).
- **S21–S22 views and invariants:** Eight predictor factors, separate `y`, 185 observed predictor category dimensions, binary one-hot X, and sorted item arrays. Class is excluded from X and represented exactly once in items. Item/one-hot population parity and category cardinality checks passed for 10,656 transaction-eligible source rows. The paper's 132 dimensions (U08) were not forced; eligibility is a reconstruction rule, not a published parameter.
- **S23–S25 evidence and run gates:** Table I source/person components, missingness, row counts, category profiles, class balance, temporal parse quality, duplicate-ID evidence, and two descriptive SVGs were generated and hash-indexed. 2023 selected-province data contain 294 repeated-ID groups / 318 excess records; full-year S16 audit remains 1,641 / 1,702. No deduplication occurred. The prior 2019 21,052 all-empty rows remain in raw and canonical files and have no province label, so exact-label province selection leaves them outside the selected view; no content-based deletion occurred.
- **U09 / next computation gate:** No SMOTE-Tomek, Apriori, CAR, pruning, or extension experiment was run. Existing synthetic-feature validity and author-mapping blockers remain in force. Transaction views are structurally validated inputs for later review, not certified paper-equivalent populations.
- **Artifact correction history:** Initial successful output suffix `2e3ca7fa` is retained unchanged; its report represented selected source-record minus paper-individual count as a numeric difference. This is scientifically non-comparable. The corrected final suffix `79e4fe83` replaces this with `NOT_COMPARABLE_DIFFERENT_UNITS`; its manifest fingerprints the corrected implementation and files. Use the corrected final run for future work; preserve the earlier output as superseded history.

Validation evidence: all 45 repository unit tests passed; the source manifest and six SHA-256 fingerprints were reverified; generated item and one-hot populations matched and passed binary/cardinality/parity assertions; `git diff --check` passed; raw source files were not written. The U01–U19 issue states remain unchanged and author-exact gaps remain open.

## BDA-STEP-13 issue-resolution cross-reference

Added 17 November 2026 after S29–S31. This is a cumulative evidence pointer, not a replacement for the original issue narratives, their STEP-06 resolution states, or the frozen independent policy. STEP-13 resolves no original-author method issue. “STEP-13 outcome” describes whether this independent experiment adds evidence, exercises a proposal, or leaves the question open.

| Issue | First observed | Affected stages | Current STEP-06 state (unchanged) | STEP-13 evidence and outcome |
|---|---|---|---|---|
| U01 | BDA-STEP-04 / S01 | S13–S17, S19–S31 | BLOCKED_PENDING_EVIDENCE | Current six-file source ID reverified; historical author snapshot equivalence remains unknown; baseline counts are not author-exact. |
| U02 | BDA-STEP-04 / S01 | S16, S18–S21, S25–S31 | RECONSTRUCTION_DECISION_PROPOSED | Frozen independent predictor/class representation was used; rule comparison does not identify the authors' ninth/tenth field interpretation. |
| U03 | BDA-STEP-04 / S01 | S18–S21, S25–S31 | BLOCKED_PENDING_EVIDENCE | Existing local identity/direct-map vocabulary was consumed. Published Tables V–VII examples remain unmatchable without a complete author-token crosswalk; no mapping was inferred. |
| U04 | BDA-STEP-04 / S01 | S16–S19, S25–S31 | RECONSTRUCTION_DECISION_PROPOSED | Counts use STEP-11 independent source-record severity; this is not the paper's affected-person unit and does not resolve label semantics. |
| U05 | BDA-STEP-04 / S01 | S16, S18–S21, S25–S31 | RECONSTRUCTION_DECISION_PROPOSED | Threshold grid consumes existing STEP-11 temporal/category artifacts; no new timestamp parsing or author-bin inference occurred. |
| U06 | BDA-STEP-04 / S01 | S18–S21, S25–S31 | RECONSTRUCTION_DECISION_PROPOSED | Existing transaction eligibility and missing-factor behavior were not changed; author missing/other policy remains unknown. |
| U07 | BDA-STEP-04 / S01 | S16, S18–S21, S25–S31 | RECONSTRUCTION_DECISION_PROPOSED | No multi-vehicle/cause reprocessing occurred; the existing independent transaction view remains the comparison population. |
| U08 | BDA-STEP-04 / S01 | S20–S21, S25–S31 | BLOCKED_PENDING_EVIDENCE | No attempt was made to coerce the local 185 predictor vocabulary to the paper's 132 attributes; target divergence remains descriptive. |
| U09 | BDA-STEP-04 / S01 | S26–S31 | BLOCKED_PENDING_EVIDENCE | No SMOTE rows were mined. STEP-12 categorical-invalid diagnostic outputs remain excluded; all STEP-13 grid cells are unresampled baseline only. |
| U10 | BDA-STEP-04 / S01 | S24–S26, S30–S31 | RECONSTRUCTION_DECISION_PROPOSED | No sampler was rerun. The baseline comparison cannot recover author sampler seed, strategy, or cleanup behavior. |
| U11 | BDA-STEP-04 / S01 | S24, S27–S31 | RECONSTRUCTION_DECISION_PROPOSED | Complete cached STEP-12 Apriori candidates were threshold-filtered without a maximum itemset cap; the authors' library and enumeration constraints remain unknown. |
| U12 | BDA-STEP-04 / S01 | S24, S27–S31 | RECONSTRUCTION_DECISION_PROPOSED | Inclusive primary and strict-boundary V6 grids completed using exact count comparisons; no boundary choice is author-resolved. |
| U13 | BDA-STEP-04 / S01 | S24, S28–S31 | RECONSTRUCTION_DECISION_PROPOSED | Compound-RHS primary and severity-only V7 sensitivity both completed; paper rule-code mappings and full consequent rule are still unresolved. |
| U14 | BDA-STEP-04 / S01 | S24, S28–S31 | RECONSTRUCTION_DECISION_PROPOSED | Mainline recorded pre-lift and post-lift counts; V8 omitted lift filtering. This tests frozen ordering but does not establish the authors' full lift execution policy. |
| U15 | BDA-STEP-04 / S01 | S24, S29–S31 | RECONSTRUCTION_DECISION_PROPOSED | F09 deterministic fixed-set superset dominance and V9 strict-lift comparator were executed with removal traces; author pruning code and exact comparator remain unavailable. |
| U16 | BDA-STEP-04 / S01 | S23, S30–S31, S42 | NONBLOCKING_OPEN | All 16 Table IV and Figure 4 targets were compared. Chonburi FATAL local candidate counts are zero in the unresampled branch; Table IV's “attributes/LHS” counting unit remains ambiguous. |
| U17 | BDA-STEP-05 / V01 | S23, S31, S44 | NONBLOCKING_OPEN | Machine-readable comparison retains Results sum 12,531, Conclusion variant 12,532 (Bangkok MAJOR 342), and unsupported Guide aggregate 12,030. No target was selected or forced. |
| U18 | BDA-STEP-05 / V01 | S23, S28–S31 | NONBLOCKING_OPEN | All 30 visually verified example rows are recorded as not comparable because the source abbreviations lack a justified local token crosswalk; internal paper metric/prose contradictions remain. |
| U19 | BDA-STEP-05 / V01 and BDA-STEP-06 / S02 | S22, S27–S31 | RECONSTRUCTION_DECISION_PROPOSED | Exact count-based joint-occurrence support/confidence/lift were used and checked on 231,025 retained rules. This implements the frozen independent interpretation; printed equation ambiguity and author-code behavior remain open. |

### Operational traceability audit through BDA-STEP-13

Available operational logs exist for BDA-STEP-01, -02, and -04 through -12. BDA-STEP-03 has no standalone implementation log; its retrospective scope is represented in the progress tracker and STEP-03-related reconciliation notes, and should not be mistaken for a contemporaneous command-level record. For historical steps, exact commands or transient failed-run output not present in those documents remain UNKNOWN. STEP-13 records all run attempts, errors, superseded outputs, corrections, final outcomes, and hashes in its own step log. No earlier log was rewritten or deleted while completing this audit.

## BDA-STEP-14 — Balanced sensitivity evidence and operational crosswalk

This append-only record supplements, and does not replace, the STEP-06 resolution classifications or STEP-12/13 evidence. Full run details and numerical tables are in [BDA-STEP-14 log](implementation_logs/BDA-STEP-14_BALANCED_MINING_SENSITIVITY.md).

| Issue | First observed | BDA-STEP-14 evidence | Current state after this step |
|---|---|---|---|
| U01 | BDA-STEP-04 / S01 | The six raw hashes and source ID were reverified; this does not recover the authors' historical snapshot. | `BLOCKED_PENDING_EVIDENCE` — unchanged |
| U03 | BDA-STEP-04 / S01 | Identity tokens from recovery rows remain raw-category identities; author location/collision maps were not recovered. | `BLOCKED_PENDING_EVIDENCE` — unchanged |
| U04 | BDA-STEP-04 / S01 | Labels and sampler targets are source-record severity, not affected-person counts. | `RECONSTRUCTION_DECISION_PROPOSED` — author unit unresolved |
| U05 | BDA-STEP-04 / S01 | 9,357 rows excluded by the frozen month parser are uniquely valid/year-consistent under M/D/YYYY when D/M/YYYY is impossible; ambiguous slash dates were not reinterpreted. | `RECONSTRUCTION_DECISION_PROPOSED` exercised only as a separate parser sensitivity; author date policy unresolved |
| U06 | BDA-STEP-04 / S01 | 429 uniquely parseable month candidates still fail the unchanged vehicle-category gate (all 429 have missing vehicle); no category or injury imputation was introduced. | `RECONSTRUCTION_DECISION_PROPOSED` — no author missing/other policy resolved |
| U09 | BDA-STEP-04 / S01 | STEP-12 fractional one-hot outputs remain diagnostic-only. Six new RandomOverSampler populations produce complete source-row copies and pass binary/factor/class validation. | `BLOCKED_PENDING_EVIDENCE` for original SMOTE-Tomek; valid independent ROS sensitivity is not author-method evidence |
| U10 | BDA-STEP-04 / S01 | ROS `auto`, seed 42 is a new independent sensitivity; it cannot recover the authors' sampler parameters. | `RECONSTRUCTION_DECISION_PROPOSED` — original settings unresolved |
| U12–U15 | BDA-STEP-04 / S01 | Frozen threshold variants, CAR policies, strict lift filter, and F09 pruning were applied to balanced populations as sensitivity branches. | Original-method states unchanged; no author parameter is resolved |
| U16–U18 | BDA-STEP-05 / V01 | New Table III/IV/Figure 4 and published-rule comparisons remain numeric-only; 12,030/12,531/12,532 and 341/342 remain distinct. | `NONBLOCKING_OPEN` — unchanged |
| U19 | BDA-STEP-05 / V01 | Exact joint-occurrence metrics used by the frozen independent protocol; no equation or author-code ambiguity was resolved. | `RECONSTRUCTION_DECISION_PROPOSED` — unchanged |

### BDA operational ID / Master Guide crosswalk

The authorized operational BDA-STEP-14 ticket is the additional balanced-mining sensitivity module after BDA-STEP-13. It applies S26–S31 methods to separately labeled populations. S32 is a distinct related-work/research-gap validation step and remains **NOT COMPLETED**. The older frozen implementation backlog assigned some operational BDA labels to different S identifiers; that conflict is preserved rather than silently renumbered. Master Guide S01–S44 identifiers are unchanged. See the step log for the full crosswalk and current ticket scope.
