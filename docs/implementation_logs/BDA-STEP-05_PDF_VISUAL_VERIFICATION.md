# BDA-STEP-05 — Original Paper PDF Visual Verification

## 1. Identity, date and phase

- Operational step: BDA-STEP-05.
- Verification requirement: V01, supporting Master Guide S01.
- Date: 16 November 2026 (Asia/Karachi client date).
- Phase: scientific evidence verification and documentation.
- Final status: VERIFIED for actual local visual inspection; unresolved scientific interpretation is not marked resolved.

## 2. Objective and initial conditions

Resolve the prior inability to view rendered Tables I–VII, Figures 1–4 and equations (1)–(3). S01 was PARTIAL because STEP-04 relied on publisher text rather than local page images.

Branch: master. HEAD: 9c747e6ebeb49abfc363c37dab8002ef761d1e5e.
Initial working tree contained modified docs/PROGRESS.md and untracked AGENTS.md, PAPER_ANALYSIS.md, DECISION_LOG.md, and STEP-01/02/04 logs. These earlier files/changes were preserved outside this task's approved updates.

## 3. Inputs and dependencies

Read AGENTS.md, docs/PROGRESS.md, docs/PAPER_ANALYSIS.md, docs/DECISION_LOG.md, STEP-04 implementation log, configs/environment.yaml and relevant Master Guide S01/S02 requirements. Reviewed existing source/target records to avoid a duplicate analysis.

Primary source:
`/mnt/c/Users/PMLS/Desktop/MS/3rd-Semester/big data/Project/project-guide/1.Association Rule Mining of Road Traffic Accidents in Thailand.pdf`.

Local SHA-256:
`3edf2f69f698a0e3ae8cbf8d01e891fbf6e8cb9b93206f1f01b9112297eea1b6`.

The source has nine pages, printed 28613–28621. Existing highlights in the local PDF were visible and predated this step. No annotation was added.

## 4. Commands and actions performed

- Read mandatory context and relevant guide sections using cat/sed.
- Inspected git status --short --untracked-files=all, git branch --show-current and git rev-parse HEAD.
- Checked existing Linux PDF commands/libraries: pdftoppm, pdftocairo, mutool, gs, ImageMagick/browser commands and Python PDF packages were unavailable.
- Inspected existing Windows application/runtime availability. An initial powershell.exe version query failed in the WSL sandbox with a vsock socket error. Retried outside the sandbox through execution approval; existing PowerShell 5.1 was accessible.
- Loaded the original Windows file path through Windows.Storage.StorageFile and Windows.Data.Pdf.PdfDocument.LoadFromFileAsync.
- Called PdfPage.RenderToStreamAsync with render options and in-memory streams. Initial AsTask overload invocation failed; reflection over the non-generic IAsyncAction overload fixed the invocation without installing or changing software.
- Rendered pages 2–8, then pages 1/9 to inspect the entire paper for the disputed aggregate. Base64 image bytes crossed stdout; Python standard-library base64 decoding wrote temporary PNGs under /tmp/bda-step-05-visual/.
- Viewed every page using view_image. Scientific observations below come from the local rendered PDF; the publisher was opened as a secondary text reference, not redownloaded over the local document.
- Reviewed table transcriptions, figure labels and equations; performed arithmetic on published counts only.
- Updated only authorized documentation and ran the final consistency/scope checks described below.

These inline rendering/inspection commands are document-reading utilities, not experimental implementation code. No script file, package, research algorithm or persistent image artifact was created in the repository.

## 5. Files created or modified

Created:

- docs/implementation_logs/BDA-STEP-05_PDF_VISUAL_VERIFICATION.md

Updated:

- docs/PAPER_ANALYSIS.md
- docs/DECISION_LOG.md
- docs/PROGRESS.md

Temporary viewing aids:

- /tmp/bda-step-05-visual/page-1.png through page-9.png.

Necessity/location justification was stated before rendering: raster pages were necessary for visual inspection when Linux PDF readers were absent. They are transient /tmp aids and are not committed, registered as experiment outputs, or required permanent research artifacts. Durable observations are recorded with the immutable source fingerprint and page locations.

## 6. Verified tables and comparison findings

| Table | Local PDF / printed page | Comparison to existing PAPER_ANALYSIS.md | Correction required |
|---|---|---|---|
| I | 3 / 28615 | All nine counts, percentages, province totals and individual-based header match | None; person/incident semantics still U04 |
| II | 3 / 28615 | All nine factor rows, time bins, codes and examples match the documented meaning | None numerically; visible PVA spelling “ananym” is not silently repaired; ten-vs-nine conflict remains |
| III | 4 / 28616 | All nine class counts match | None |
| IV | 5 / 28617 | All sixteen cells and support/confidence labels match | None; “attributes” vs LHS-combination meaning remains unresolved |
| V | 6 / 28618 | Ten rules, all antecedent/consequent tokens and thirty metric cells match | None; V.1/V.2 support inconsistency is visibly in source |
| VI | 7 / 28619 | Ten rules and thirty metric cells match, including compound RHS and VI.10 lift 3.469652 | None |
| VII | 7 / 28619 | Ten rules and thirty metric cells match; VII.6 lift is printed 1.60961 | None |

No table number was unreadable at the inspection resolution. This confirms faithful transcription, not correctness of all reported values.

## 7. Verified figures and remaining graphical uncertainty

- Figure 1, p2/28614: all four modules, province branches, directed sequence and final provincial rule-set outputs were inspected. Workflow matches the methodology specification.
- Figure 2, p4/28616: x axis Accident severity levels (FATAL/MAJOR/MINOR); y axis Number of items, ticks 0–12000 by2000; legend Bangkok blue, Chonburi orange, Nakhon Ratchasima gray. Bars lack numeric labels. No exact counts were guessed from height.
- Figure 3, p4/28616: x axis The main types of vehicles; y axis Number of items, ticks 0–5000 by500; same province legend. The visible rotated vehicle codes are recorded in PAPER_ANALYSIS.md section9 without inventing code expansions. Exact bar values are not labeled; underlying data remain U16.
- Figure 4, p6/28618: x axis Confidence Thresholds at0.4/0.5/0.6/0.7; y axis Number of Rules at0–500 by50. Four support series .01/.02/.03/.04 are blue/orange/gray/yellow. All sixteen point labels are readable and transcribed below.

| Support | conf0.4 | conf0.5 | conf0.6 | conf0.7 |
|---|---:|---:|---:|---:|
| 0.01 | 460 | 279 | 205 | 73 |
| 0.02 | 189 | 146 | 109 | 33 |
| 0.03 | 82 | 53 | 42 | 6 |
| 0.04 | 70 | 41 | 30 | 3 |

These are exact visible labels, not estimates and not Table IV attribute counts. The small rotated Figure3 “MN” spelling/expansion is not treated as a verified source-code mapping; raw codebook interpretation remains open.

## 8. Equations and implementation-relevant ambiguity

All three equations are visible on p5/28617.

- Equation1: support(A=>B)=support(A union B), expanded as cardinality of the UNION of record sets containing A and containing B, divided by total records.
- Equation2: support(A union B)/support(A). Antecedent support is the denominator.
- Equation3: support(A union B)/(support(A)*support(B)). The denominator is a product.

The record-set union in equation1 literally counts A OR B, while joint itemset occurrence uses the intersection of record sets. The guide assumes the coherent joint-occurrence definition. This discrepancy is now U19, OPEN and BLOCKING for faithful metric implementation. The printed equation was transcribed; no correction or author-intent claim was applied. Population identity and zero-denominator policy remain separate unresolved implementation requirements.

## 9. Rule-count contradictions and identifier mapping

- The Results cells on local p6–7 give pruned counts302/248/3481,246/341/4472,688/141/2612. Their derived sum is12531.
- All nine local pages were visually inspected; 12030/12,030 was not found as an aggregate in the paper. The Master Guide states12030, inconsistent with its own listed cells. Record it as an unsupported guide aggregate rather than an author target.
- Results III.B.2, local p6/28618, right column: Bangkok MAJOR=341.
- Conclusion IV, local p8/28620, right column: Bangkok MAJOR=342.
- Using the Conclusion variant gives derived total12532. No source says which of341/342 is authoritative, so the discrepancy stays OPEN.

Issue-ID crosswalk: the STEP-05 request labels the Bangkok discrepancy U18, but the existing register already includes it under U17 and uses U18 for example-rule/prose inconsistencies. Preserve U17 with aggregate/Bangkok subissues, cross-reference it under U18, and retain U18's existing scope. U01–U18 remain tracked; no silent renumbering occurred.

## 10. Issues, root causes and resolutions applied

The prior rendering problem was tool availability, not an unreadable source: existing Windows Runtime rendering supplied local page images. Sandbox IPC and an AsTask overload error were overcome with execution approval and corrected runtime invocation.

Visible source contradictions persist: ten-vs-nine fields, record-set union notation, inconsistent supports/metrics/prose, and341/342. Their scientific causes are unknown; visibility is resolved while author intent remains open.

No numerical value in the existing Tables I/III/IV/V–VII ledger was changed. Added exact Figure4 labels, literal equations and evidence distinctions. V01 is VERIFIED; S01 is VERIFIED for bounded specification coverage. This does not imply that the method is fully specified or reproduced.

## 11. Remaining unresolved issues

U01–U18 remain OPEN; U19 was added. Figures2/3 exact unlabeled bar values, Table IV counting unit, complete mappings, original snapshot, severity semantics, synthetic encoding, sampling settings, RHS and pruning remain unresolved. Publisher/local byte identity was not asserted; verification now uses the actual local source directly.

## 12. Validation and evidence/output locations

Re-read updated scientific documentation and this log; reviewed the full thirty-rule ledger against the rendered local pages. Verified U01–U18 remain present and OPEN; distinguished V01 completion from scientific issue resolution. Rechecked published-cell sums and exact Figure4 label matrix. Compared protected/reference SHA-256 values and six raw CSV filename/size/mtime baselines after documentation changes. These raw metadata checks do not establish historical byte identity; CSV contents were never parsed or modified.

Ran git diff --check and final Git status. Final results are retained in this step's conversation. No experimental code, package change, Git history change or source/reference write was performed.

Evidence locations: fingerprinted local PDF and page references above; PAPER_ANALYSIS.md section9; DECISION_LOG.md U17–U19/V01; PROGRESS.md. Temporary PNGs are optional transient viewing aids, not sole scientific provenance.

## 13. Final status, next action and approval checkpoint

V01 VERIFIED; S01 specification/evidence inventory VERIFIED; empirical reproduction not started and all scientific U issues OPEN.

Recommended next task is S02 after explicit approval, prioritizing U01/U03/U09/U13/U15 and U19 as a metric gate. S02 investigation and author contact were not begun in this verification task.
