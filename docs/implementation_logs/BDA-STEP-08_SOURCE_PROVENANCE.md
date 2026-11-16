# BDA-STEP-08 — Source Inventory and SHA-256 Provenance Manifest

## 1. Step ID, title, date and phase

- Operational ID: BDA-STEP-08 — Implement Source Inventory and SHA-256 Provenance Manifest.
- Master Guide: S13 source inventory/provenance and S14 manifest.
- Date: 16 November 2026 (Asia/Karachi session date; command timestamps not reconstructed).
- Phase: initial research implementation; source provenance only.

## 2. Objective

Inventory and fingerprint the six existing annual Thailand TRAMS source files using streaming SHA-256. Keep the raw directory immutable and produce a deterministic, validated manifest.

## 3. Initial conditions

Repository: `/home/humaira/projects/bda_stability_aware_arm`; branch `master`; HEAD `9c747e6ebeb49abfc363c37dab8002ef761d1e5e`. Current working tree already had BDA-STEP-01–07 and AGENTS/scientific documentation uncommitted or untracked. No code implementation existed. Six expected CSVs and historical sizes had been recorded by prior audits; source hashes had not.

Used existing `.venv` Python 3.12.3. No package installation or upgrade occurred. `.gitignore` excludes `artifacts/` and `data/raw/`.

## 4. Inputs and dependencies

Read `AGENTS.md`, `docs/PROGRESS.md`, `docs/IMPLEMENTATION_PROTOCOL.md`, `docs/DECISION_LOG.md`, STEP-06 and STEP-07 implementation logs, relevant prior logs, `configs/environment.yaml`, `.gitignore`, and Master Guide S13–S15. The frozen protocol specifies six expected names, chunked SHA-256, deterministic canonical source ID, fail-closed inventory, no overwrite of a different manifest, and stdlib-first implementation.

Inputs: `data/raw/trams_2019_2024/accident2019.csv` through `accident2024.csv`. No CSV parsing or decoding was performed.

## 5. Commands executed

```bash
cat AGENTS.md
cat docs/PROGRESS.md
cat docs/IMPLEMENTATION_PROTOCOL.md
cat docs/DECISION_LOG.md
cat docs/implementation_logs/BDA-STEP-07_IMPLEMENTATION_FREEZE.md
sed -n '210,290p' '/mnt/c/Users/PMLS/Desktop/MS/3rd-Semester/big data/Project/project-guide/MASTER_IMPLEMENTATION_GUIDE.md'
git status --short --branch --untracked-files=all
git rev-parse HEAD
cat .gitignore
cat configs/environment.yaml
.venv/bin/python --version
sed -n '290,315p' '/mnt/c/Users/PMLS/Desktop/MS/3rd-Semester/big data/Project/project-guide/MASTER_IMPLEMENTATION_GUIDE.md'
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p test_artifacts.py -v
PYTHONPATH=src .venv/bin/python -m bda_arm.shared.artifacts inventory --raw-dir data/raw/trams_2019_2024 --output artifacts/manifests/raw_sources.json
PYTHONPATH=src .venv/bin/python -m bda_arm.shared.artifacts inventory --raw-dir data/raw/trams_2019_2024 --output artifacts/manifests/raw_sources.json
PYTHONPATH=src .venv/bin/python - <<'PY'
import json
from pathlib import Path
from bda_arm.shared.artifacts import load_manifest, verify_manifest_sources
p = Path('artifacts/manifests/raw_sources.json')
manifest = load_manifest(p)
verify_manifest_sources(manifest)
print(json.dumps({'valid': True, 'source_id': manifest['source_id'], 'source_count': manifest['source_count'], 'manifest_bytes': p.stat().st_size}, sort_keys=True))
PY
sha256sum data/raw/trams_2019_2024/accident*.csv
git diff --check
git status --short --untracked-files=all
```

Tests create temporary synthetic files in a temporary directory; they do not use or change the real raw data.

## 6. Files created or changed

Created `src/bda_arm/__init__.py`, `src/bda_arm/shared/__init__.py`, `src/bda_arm/shared/artifacts.py`, `tests/test_artifacts.py`, ignored generated `artifacts/manifests/raw_sources.json`, and this log. Updated `docs/PROGRESS.md`.

No other file was intentionally modified. No scientific artifacts, configs, dependency lock, or research pipeline were changed.

## 7. Manifest identity and source fingerprints

Deterministic source ID: `c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45`.

| Year | Filename | Bytes | SHA-256 |
|---:|---|---:|---|
| 2019 | `accident2019.csv` | 9186050 | `6c91ec98dc101ed6f9bf6899242db2d256e3a4a971d540033b14985838060988` |
| 2020 | `accident2020.csv` | 11039682 | `b6511b50ae27eda5414267f366d39016948ea95290e5274e41823441f3546d3c` |
| 2021 | `accident2021.csv` | 10379365 | `044f8ae0a918ec25139bef24257fe274fd17d9bfab2512c0780a7a4bbf5d50f0` |
| 2022 | `accident2022.csv` | 10567379 | `6f7c543a302906925e32fbf6b8da5d2b1920266489ae1c978fd9887d63c4698e` |
| 2023 | `accident2023.csv` | 12093622 | `4d6dbfa4b8e1f4dd476d81062a01c10a858b7acd174fef20cb18f29ad2fbbd55` |
| 2024 | `accident2024.csv` | 11260816 | `2ca1e832a4fa8d29ef6adfe52623a9b447a7f0b12e61e6e7e795a1b6e4be4a10` |

For all files, `source_url` and `acquisition_date` are `UNKNOWN`; observation time was not substituted for download time. Manifest entries retain absolute source location and project-relative path. The source ID hashes canonical JSON of sorted year/path/size/hash records. No timestamp is included, so unchanged inputs yield byte-identical JSON.

## 8. Implementation behavior

`artifacts.py` accepts only the exact six expected directory entries. Missing entries, extra entries, non-regular files, empty/unreadable files, year/name mismatches, invalid manifests, duplicate year mappings, source changes during hashing, changed fingerprints, and conflicting pre-existing manifest content raise `ManifestError`. SHA-256 reads use 1 MiB binary chunks. The writer validates first, writes atomically, permits an identical rerun, and refuses a different or invalid existing manifest. The CLI verifies all source hashes after writing. No CSV content is loaded into memory or altered.

Tests cover hashes/bytes/UNKNOWN provenance, deterministic regeneration, safe identical output reuse, missing/unexpected entries, duplicate years, changed sources and conflicting overwrite refusal.

## 9. Actual findings and issues

All six expected filenames were present; no unexpected directory entries were encountered. Manifest generation and immediate regeneration returned the same source ID and all six same hashes. The manifest loaded and validated, then each source was rehashed successfully. Independent `sha256sum` output agrees with manifest values.

A first documentation-writing shell command had a quoting/heredoc delimiter collision and exited before creating/updating any documentation. It did not alter code, raw files, or the manifest. The log was then written with a distinct heredoc delimiter; no data or code workaround was needed.

## 10. Validation and raw-data integrity

- Automated validation: six unittest cases passed; exit status 0.
- Manifest structure and source ID: valid; source_count=6; years unique and exactly 2019–2024.
- Determinism: two CLI generations produced the same source ID/hash output; identical existing JSON was accepted. Manifest validation and rehash passed.
- Fingerprint consistency: explicit verification passed for all six files; independent `sha256sum` matched.
- Raw immutability: files were opened read-only and streamed in binary chunks; no writes or CSV parsing occurred.
- Dependencies: `.venv/bin/python` 3.12.3; no installation, upgrade, Spark process, or scientific experiment.
- `git diff --check`: exit 0, no output.
- Manifest path is ignored by `.gitignore`; it does not appear in Git status.

## 11. Remaining provenance limitations

The current file hashes fingerprint the present working snapshot only. Historical download dates, exact official resource URLs for the local copies, original source revision, and byte identity with the authors' 2019–2024 extract remain unknown. Hashes do not establish schema correctness, record counts, occurrence-year coverage, encoding, or equivalence to the paper's reported 129,033 national records. Those checks belong to STEP-09 profiling. No source manifest existed before this step; the generated manifest is the first current local fingerprint record.

## 12. Resolution applied and final status

S13 expected-file inventory and S14 current-source fingerprinting are VERIFIED for this bounded ticket. This does not claim historical snapshot equivalence or complete scientific provenance. BDA-STEP-08 is COMPLETE / VERIFIED within scope.

## 13. Next recommended task

BDA-STEP-09 — CSV encoding, schema, and year-wise record profiling (Master Guide S15). It may begin using the verified manifest, strict read-only parsing, and no source rewriting. Report parser behavior and actual year/schema findings without tuning or filtering to paper totals.
