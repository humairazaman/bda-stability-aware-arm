# Repository Instructions

These instructions apply to work in this repository. Follow the current user request and higher-priority system/developer instructions. Do not assume that a reported status, prior push, or old environment note proves the current state.

## Project Identity and Location

- Project: `bda_stability_aware_arm`, an existing research project in `/home/humaira/projects/bda_stability_aware_arm`.
- Keep the working project in the Ubuntu WSL2 filesystem. Do not recreate, copy, or restructure it under Windows.
- Original paper: *Association Rule Mining of Road Traffic Accidents in Thailand* (Kuptabut & Songleknok, 2025).
- Proposed extension: *Cross-Regional Stability-Aware Association Rule Selection Using Frequent Itemset Mining and Apache Spark*.
- Verify the current Git branch, HEAD, remotes, and working-tree state when relevant. Never assume the branch name or that a prior push represents the current remote state.

## Required Context Before Implementation

At the start of each new implementation conversation, before editing or running experiments:

1. Read this `AGENTS.md`.
2. Read `docs/PROGRESS.md`.
3. Inspect relevant files under `docs/implementation_logs/`, if present.
4. Read `configs/environment.yaml`.
5. Check `git status --short --branch`, the current branch, and HEAD.
6. Review the relevant sections and dependencies in the Master Implementation Guide.
7. Identify the last evidence-backed `VERIFIED` step and the next dependency-ready pending step; do not infer the next step from numbering alone.
8. Separate independently verified evidence, reported historical results, and unresolved assumptions.

Use the progress tracker as the central status record, but reconcile it against current files and evidence. Flag stale or conflicting entries; update them only when the task authorizes documentation changes. Do not mark a step `VERIFIED` without supporting evidence.

## Original Paper and Reference Documents

Reference directory:

`/mnt/c/Users/PMLS/Desktop/MS/3rd-Semester/big data/Project/project-guide`

Expected references in that directory:

- Original paper: `1.Association Rule Mining of Road Traffic Accidents in Thailand.pdf`
- `MASTER_IMPLEMENTATION_GUIDE.md`
- `MASTER_IMPLEMENTATION_GUIDE.docx`
- `INITIAL_SETUP_CHECKLIST.md`
- `PROJECT_PROGRESS_TRACKER.md`

Use the original paper as the primary scientific source for reproducing the authors' method. Use the Master Implementation Guide for sequencing, architecture, reproducibility requirements, and recorded open issues. If both Markdown and DOCX guide versions exist, compare their dates, versions, and material content before choosing one; do not silently substitute another guide. If a reference cannot be read, report that limitation.

Before implementing a paper-specific method, inspect the relevant paper tables, figures, equations, and method descriptions. If the paper and guide differ, document the discrepancy and preserve competing interpretations until resolved. Never invent missing mappings, parameters, processing rules, or results. Distinguish paper-specified facts from proposed engineering choices. Do not contact authors or send messages without explicit authorization.

## Research Architecture

Maintain two distinct research branches over shared, validated source ingestion and preprocessing:

1. **Paper reproduction:** Python preprocessing, SMOTE-Tomek, Apriori, class association rules (CARs), rule metrics, and pruning, following the paper where specified and recording deviations where it is not.
2. **Proposed extension:** Spark FP-Growth candidate mining, regional association metrics, stability-aware selection, and held-out-region evaluation.

Do not attribute Apache Spark or Hadoop to the original paper. Do not use synthetic balanced data as though it represented raw accident prevalence. Keep paper-reproduction and extension inputs, configurations, and results identifiable and separate.

## Existing Environment

- Preserve the existing Ubuntu WSL2 project, `.venv`, Java installation, and PySpark installation.
- Treat `configs/environment.yaml` as the current recorded environment configuration, then verify actual versions when needed.
- Do not reinstall, upgrade, or replace dependencies without demonstrating a need and obtaining approval.
- Respect the laptop's available memory and storage. Run one resource-intensive job at a time, avoid collecting full distributed datasets to the driver, and do not start large experiments without approval.

## Dataset and Artifact Safety

- Raw source files are under `data/raw/trams_2019_2024/` and must be treated as immutable.
- Never overwrite, delete, normalize, re-save, or preprocess raw CSV files in place.
- Establish and preserve source provenance and hashes before downstream processing; use versioned intermediate datasets and artifact manifests.
- Do not commit raw datasets, secrets, `.venv/`, or large generated artifacts. Follow `.gitignore` and inspect staged files before any commit proposal.

## Step-by-Step Work

- Follow Master Implementation Guide identifiers `S01`–`S44` without renumbering or conflating them with operational IDs `BDA-STEP-XX`.
- Work on one approved step at a time. Before implementation, state the intended scope and files to create or modify; avoid duplicate code and repeated preprocessing.
- Keep changes within the authorized scope. Do not begin dependent implementation while required scientific or data-quality blockers remain unresolved.
- Document actual findings, assumptions, deviations, and validation. Run appropriately scoped validation for approved implementation work; do not run large experiments without approval.

## Persistent Documentation

- Keep `docs/PROGRESS.md` as the central project progress tracker.
- Store operational step records under `docs/implementation_logs/` using `BDA-STEP-XX_DESCRIPTIVE_NAME.md`.
- Create or update a step log only when that step is authorized. Do not create placeholder logs or directories as part of unrelated work.
- Each step record should include:
  1. Step ID and title
  2. Date and project phase
  3. Objective
  4. Initial conditions
  5. Inputs and dependencies
  6. Commands and actions performed
  7. Files created or modified
  8. Actual findings
  9. Issues encountered
  10. Root-cause analysis
  11. Resolution applied
  12. Remaining unresolved issues
  13. Validation performed
  14. Evidence and output locations
  15. Final status
  16. Next recommended step

## Git Safety

- Preserve existing Git history. Do not automatically commit, push, pull, fetch, change remote settings, switch branches, or rename branches.
- Obtain approval before changing branches or remote configuration, or before destructive Git/filesystem actions.
- Inspect diffs and staged files before proposing a commit. Never stage raw data, secrets, `.venv/`, or large generated artifacts.

## Communication and Documentation Language

- Explain project work and decisions to the owner in Roman Urdu.
- Write technical documentation, code, filenames, commands, and configuration values in English.
- Clearly distinguish verified findings from historical reports and assumptions.
- Raise approval checkpoints for meaningful scope changes, installations, large experiments, or other actions that need authorization. Do not repeat confirmation requests for actions already authorized.
