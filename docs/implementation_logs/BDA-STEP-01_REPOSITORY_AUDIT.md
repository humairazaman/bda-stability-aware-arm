# BDA-STEP-01 — Repository Audit

- Operational step: BDA-STEP-01
- Audit date: 16 November 2026 (conversation client date; exact execution times not retained here).
- Record created: 16 November 2026 during BDA-STEP-03.
- Phase: operational audit and research handover.
- Final status: VERIFIED for the bounded read-only audit; scientific reproduction is not verified.

## Objective, initial conditions, inputs and dependencies

Inspect the existing Ubuntu WSL2 repository, guide versions, Git state, environment, and six annual TRAMS CSV files before implementation. Inputs were repository files, the external reference directory, and the user's audit instructions.

This retrospective record uses the BDA-STEP-01 response and tool outputs accessible in the current conversation. Historical setup claims are retained as reported, rather than converted into newly executed validations.

## Files and references inspected

The first attempted read of repository-root AGENTS.md failed because it did not exist at that time. The audit then read docs/PROGRESS.md, configs/environment.yaml, .gitignore, and requirements.lock in the required order.

External directory:
`/mnt/c/Users/PMLS/Desktop/MS/3rd-Semester/big data/Project/project-guide`

Actual inventory:

| Document | Bytes | Review evidence |
|---|---:|---|
| MASTER_IMPLEMENTATION_GUIDE.md | 69126 | Entire 504-line guide read |
| MASTER_IMPLEMENTATION_GUIDE.docx | 69149 | Full body extracted in memory and compared with Markdown |
| INITIAL_SETUP_CHECKLIST.md | 2867 | Entire document read |
| PROJECT_PROGRESS_TRACKER.md | 5229 | Entire document read |
| 1.Association Rule Mining of Road Traffic Accidents in Thailand.pdf | 918947 | Local file type/hash inspected; publisher PDF text consulted online |

Both guides state Version 1.0, prepared 11 November 2026. File modification times were 11:43:48 for DOCX and 11:44:16 for Markdown on that date, at +05:00. Normalized text comparison returned 0.999440966 similarity; differences were code-fence labels and list formatting. Markdown was selected as the equivalent primary reading copy. DOCX internal metadata contained a default 2013 date and was not accepted as the document preparation date.

The final STEP-01 report described the local PDF as reviewed. The underlying tool evidence is narrower: local PDF readers/libraries were unavailable, so file inspection was local and method/results text review used the publisher PDF at https://etasr.com/index.php/ETASR/article/download/12933/5771. Local-to-publisher byte identity and independent visual review of all paper tables/figures were not established. S01 remains pending formal verification.

## Commands and checks supported by conversation evidence

The tool history supports these read-only checks; this is a selected command record, not a reconstructed shell transcript:

- cat of the required repository files and two external Markdown support documents.
- git status --short --branch; git branch --show-current; git rev-parse HEAD.
- git remote -v; git branch -vv; git log -1; git ls-files.
- git ls-remote origin HEAD refs/heads/master (failed; see issues).
- find/ls/stat inventory of references and raw CSVs; file inspection of external documents.
- sed reads covering the complete Markdown guide; Python standard-library ZIP/XML extraction and text comparison of DOCX.
- uname -a; cat /etc/os-release; python3 --version; .venv/bin/python --version; java -version.
- .venv/bin/python -m pip show numpy py4j pyspark; lscpu; nproc; free -h; df -h / /mnt/c.
- sha256sum requirements.lock; searches for manifest/checksum candidates; git check-ignore on a raw CSV.

No source manifest was created and no raw CSV content was parsed, preprocessed, or hashed.

## Repository and Git findings

- Root: /home/humaira/projects/bda_stability_aware_arm, on the Ubuntu filesystem.
- Branch: master.
- HEAD: 9c747e6ebeb49abfc363c37dab8002ef761d1e5e.
- Commit date/message: 11 November 2026; Initial project setup: PySpark environment verified.
- Initial and final working tree: clean.
- origin: https://github.com/humairazaman/bda-stability-aware-arm.git.
- Local origin/master matched HEAD; this is cached evidence only.
- Tracked files: .gitignore, configs/environment.yaml, docs/PROGRESS.md, requirements.lock.
- Raw files were ignored by .gitignore.

## Dataset inventory

Directory: data/raw/trams_2019_2024/.

| Year label | Filename | Bytes |
|---|---|---:|
| 2019 | accident2019.csv | 9186050 |
| 2020 | accident2020.csv | 11039682 |
| 2021 | accident2021.csv | 10379365 |
| 2022 | accident2022.csv | 10567379 |
| 2023 | accident2023.csv | 12093622 |
| 2024 | accident2024.csv | 11260816 |

Year coverage here means filename coverage, not validated dates inside records. Six nonempty files were verified. No source SHA-256 manifest candidate was found. Source URLs, download dates, encoding, schema, parsed row counts, and equivalence to the paper snapshot remain unverified. The previously reported byte comparison was not rerun.

## Environment findings and historical tests

Independently observed during STEP-01: WSL2 kernel; Ubuntu 24.04.2 LTS; Python 3.12.3; Java 17.0.21.0.3; PySpark 4.3.0; NumPy 2.2.6; Py4J 0.10.9.9; Intel Core i5-1235U; four WSL processors; about 5.8 GiB WSL memory. At that audit, df reported approximately 950 GB available on / and 31 GB on /mnt/c. These are historical readings, not current capacity guarantees; virtual filesystem capacity does not guarantee host disk capacity.

Recorded configuration: .venv; local[2]; driver memory 2g; shuffle partitions 4. Windows 11, physical RAM 7.73 GB, and VS Code connection were setup reports, not independently rechecked through Windows diagnostics.

The 11 November setup record reports successful Hello PySpark, DataFrame, Parquet round-trip, FP-Growth itemsets/rules, and pip check tests on artificial data. STEP-01 did not rerun these tests. Temporary scripts were reported removed, so the narrative is not a retained machine-readable test transcript.

Initial requirements.lock SHA-256:
`599f283d0a0d1dfe250faba45e74138acce036fb9f92761dd6c1f66cab3b122f`.

## Discrepancies, issues and root-cause analysis

- External guides/trackers describe planning-only conditions; setup occurred later. Their pending installation statements are historical.
- Local progress still listed Git initialization and .gitignore creation as pending despite their presence: status documentation had not been reconciled.
- Root AGENTS.md was absent during STEP-01; it subsequently existed before STEP-02.
- Live remote verification first failed on sandbox DNS, then on unavailable HTTPS credentials. Current remote refs remained unknown.
- The three-package lock is an initial Spark environment snapshot, not a complete scientific reproduction dependency set.
- Scientific unknowns include original snapshot identity; nine versus ten retained attributes; full category mappings; person/incident severity semantics; time boundaries; NULL/other and multi-value policies; 132-feature interpretation; SMOTE fractional-value handling and settings; Apriori implementation/limits; threshold boundaries; RHS policy; lift filtering; pruning/ties; and figure source values.

## Resolution applied, validation and evidence locations

No repository files, configurations, raw data, or Git history were changed in STEP-01. Findings and proposed documentation were returned in conversation only. Root instructions were addressed later by STEP-02; progress reconciliation and this durable record belong to STEP-03.

Evidence is the accessible STEP-01 conversation report plus its tool outputs, the four original tracked files, and the external documents. Raw fingerprints and research outcomes were not established.

## Remaining issues and next step

Resolve scientific unknowns through S01 paper-to-requirement verification, then S02 issue investigation. Obtain source provenance/manifests through approved S14 work before S15 profiling; S13 file presence alone is not complete acquisition provenance. Do not automatically choose S13 as the next task.

Operational BDA-STEP IDs do not replace Master Guide S01–S44. STEP-01 completion does not complete scientific S01. No original-paper reproduction or stability-aware extension experiments have started.
