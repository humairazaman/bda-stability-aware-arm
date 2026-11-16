# BDA-STEP-02 — AGENTS.md Configuration

- Operational step: BDA-STEP-02
- Execution date: 16 November 2026 (conversation client date).
- Record created: 16 November 2026 during BDA-STEP-03.
- Phase: persistent project instructions.
- Final status: VERIFIED for instruction configuration and file review.

## Objective, initial conditions, inputs and dependencies

Configure existing root AGENTS.md for future implementation work without restructuring the project. Evidence comes from the accessible STEP-02 conversation and tool outputs, plus the current file re-read during STEP-03.

AGENTS.md existed at STEP-02 start with only an original-paper/reference policy and ten mandatory reference rules. This differs from STEP-01, when its first read failed. Its creation between the two steps was not established by these records.

Inputs: AGENTS.md, docs/PROGRESS.md, configs/environment.yaml, .gitignore, requirements.lock, STEP-01 conversation findings, Git inspection, and external reference inventory.

## Commands and actions performed

The conversation supports cat reads of the specified files; git branch --show-current; git status --short; git rev-parse HEAD; external-directory find inventory; and an apply_patch replacement of AGENTS.md. Validation re-read the complete file and searched required headings/paths with rg, then checked git status --short and git diff --name-only.

## Instructions added and files modified

Only AGENTS.md was changed during STEP-02. Added project identity and WSL location; mandatory context loading; evidence classification; paper/guide authority and discrepancies; separate reproduction and Spark extension pipelines; environment preservation; immutable raw data and versioned artifacts; approved step sequencing; distinct BDA and S identifiers; sixteen-field implementation-log requirements; progress tracking; Git safety; and Roman Urdu explanations with English technical documentation.

No implementation log was created during STEP-02 because the authorized scope allowed editing AGENTS.md only. This retrospective log is created by STEP-03.

## External references identified

Directory:
`/mnt/c/Users/PMLS/Desktop/MS/3rd-Semester/big data/Project/project-guide`

- 1.Association Rule Mining of Road Traffic Accidents in Thailand.pdf
- MASTER_IMPLEMENTATION_GUIDE.md
- MASTER_IMPLEMENTATION_GUIDE.docx
- INITIAL_SETUP_CHECKLIST.md
- PROJECT_PROGRESS_TRACKER.md

STEP-02 confirmed inventory and recorded paths; it did not repeat the scientific paper review.

## Findings, Git state and validation

- Branch before changes: master.
- HEAD: 9c747e6ebeb49abfc363c37dab8002ef761d1e5e.
- git status --short before and after: `?? AGENTS.md`.
- git diff --name-only after changes returned no tracked-file changes because AGENTS.md was untracked.
- Complete file re-read and required-section/path checks passed; the final review found no conflicting or duplicate rules.
- Dataset and installed environment were not modified by STEP-02.
- No files were staged, committed, or pushed.

## Issues, root causes, resolution and remaining concerns

The initial instruction file covered reference policy but omitted operational and implementation context. Expanding the root file supplied those instructions. Existing stale Git/progress entries and missing provenance remained outside STEP-02 scope. AGENTS.md remained untracked; live GitHub refs remained unverified from STEP-01.

Evidence locations: root AGENTS.md and the accessible STEP-02 conversation/tool outputs. No scientific assumptions were resolved and no research code or experiments were introduced.

## Next recommended step

After documentation reconciliation in BDA-STEP-03, request approval for S01 paper-to-requirement verification. STEP-02 is an operational configuration record and does not verify any scientific Master Guide step.
