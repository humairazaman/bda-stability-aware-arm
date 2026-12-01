"""Owner-executed 2025 temporal validation using frozen historical rule locks.

This module is intentionally separate from the Paper 1 preprocessing code. It
reuses its category/severity/time functions and adds only the verified 2025
Excel-serial occurrence-date adapter. Running this module executes Experiment A.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import shutil
import sys
import tempfile
import time
import traceback
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from bda_arm.shared.preprocessing import classify_severity, map_raw_category, parse_time_bin  # noqa: E402

from stability_aware_extension.spark_mining import canonical_rule_id, sha256_file  # noqa: E402


PROVINCES = ("BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA")
METHOD_GROUPS = ("four_method_selected_rule_ids", "three_ranker_selected_rule_ids")
SEVERITY_ITEMS = {"SEVERITY_FATAL": "FATAL", "SEVERITY_MAJOR": "MAJOR", "SEVERITY_MINOR": "MINOR"}
FACTOR_COLUMNS = {
    "time": "เวลา", "road": "สายทางหน่วยงาน", "month": "วันที่เกิดเหตุ",
    "vehicle": "รถคันที่1", "location": "บริเวณที่เกิดเหตุ",
    "collision": "ลักษณะการเกิดเหตุ", "cause": "มูลเหตุสันนิษฐาน", "weather": "สภาพอากาศ",
}
COUNT_COLUMNS = ("ผู้เสียชีวิต", "ผู้บาดเจ็บสาหัส", "ผู้บาดเจ็บเล็กน้อย")
PROVINCE_COLUMN = "จังหวัด"
EVENT_ID_COLUMN = "ACC_CODE"
SOURCE_YEAR_COLUMN = "ปีที่เกิดเหตุ"
ROAD_VALUES = {"ทางหลวง": "ROAD_HIG", "ทางหลวงชนบท": "ROAD_RUR", "การทางพิเศษ": "ROAD_EXP"}
WEATHER_VALUES = {"แจ่มใส": "WEATHER_CLE", "ฝนตก": "WEATHER_RAI", "มืดครึ้ม": "WEATHER_CLO", "อื่นๆ": "WEATHER_OTH"}
FOLD_HOLDOUT = {
    "holdout_bangkok": "BANGKOK",
    "holdout_chonburi": "CHONBURI",
    "holdout_nakhon_ratchasima": "NAKHON_RATCHASIMA",
}


class TemporalValidationError(RuntimeError):
    """Raised when temporal inputs, lineage, row gates, or outputs fail validation."""


def _json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise TemporalValidationError(f"Cannot read JSON {path}: {exc}") from exc


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str] | None = None) -> None:
    if fields is None:
        fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: "" if value is None else value for key, value in row.items()})


def parse_2025_date(value: str | None, year: int = 2025) -> tuple[int | None, str, str | None]:
    """Parse validated Excel day serials and the already-supported text dates."""
    if value is None or value == "":
        return None, "missing", None
    parsed: date
    try:
        if value.isdigit() or (value.count(".") == 1 and value.replace(".", "", 1).isdigit()):
            serial = Decimal(value)
            if serial != serial.to_integral_value() or serial < 1:
                return None, "invalid_excel_serial", None
            parsed = date(1899, 12, 30) + timedelta(days=int(serial))
        elif len(value) == 10 and value[4] == "-":
            parsed = date.fromisoformat(value)
        elif value.count("/") == 2:
            parsed = datetime.strptime(value, "%d/%m/%Y").date()
        else:
            return None, "unsupported_date_representation", None
    except (ValueError, OverflowError, InvalidOperation):
        return None, "invalid_date", None
    if parsed.year != year:
        return None, "filename_year_mismatch", parsed.isoformat()
    return parsed.month, "valid", parsed.isoformat()


def exact_metrics(n: int, a: int, y: int, j: int) -> dict[str, float | None]:
    if n <= 0 or min(a, y, j) < 0 or max(a, y, j) > n or not max(0, a + y - n) <= j <= min(a, y):
        raise TemporalValidationError("Invalid contingency counts")
    return {"support": j / n, "confidence": j / a if a else None, "lift": j * n / (a * y) if a and y else None}


def metric_status(n: int, a: int, y: int, j: int, floor: dict[str, Any]) -> dict[str, Any]:
    metric = exact_metrics(n, a, y, j)
    support_ok = j * int(floor["min_support_denominator"]) >= n * int(floor["min_support_numerator"])
    evidence_ok = a >= int(floor["min_antecedent_count"]) and j >= int(floor["min_joint_count"]) and support_ok
    positive_lift = a > 0 and y > 0 and j * n > a * y
    evaluable = metric["confidence"] is not None and metric["lift"] is not None
    if not evaluable:
        status = "UNDEFINED_METRIC"
    elif not evidence_ok:
        status = "BELOW_EVIDENCE_FLOOR"
    elif not positive_lift:
        status = "LIFT_NOT_ABOVE_ONE"
    else:
        status = "RETAINED"
    return metric | {"antecedent_count": a, "consequent_count": y, "joint_count": j,
                     "support_floor_qualified": support_ok, "evidence_qualified": evidence_ok,
                     "positive_lift": positive_lift, "evaluable": evaluable,
                     "retained": evidence_ok and positive_lift, "evaluation_status": status}


def source_row_id(source_sha256: str, ordinal: int) -> str:
    return hashlib.sha256(f"{source_sha256}\0{2025}\0{ordinal}".encode("ascii")).hexdigest()


def validate_expected_counts(raw_rows: int, eligible_by_region: dict[str, int], expected: dict[str, Any]) -> None:
    """Fail closed if the pinned source no longer yields the preflight cohort."""
    if raw_rows != int(expected["raw_rows"]):
        raise TemporalValidationError(f"Raw row count changed: expected {expected['raw_rows']}, observed {raw_rows}")
    if eligible_by_region != expected["eligible_by_region"]:
        raise TemporalValidationError(f"2025 eligible count drift: expected {expected['eligible_by_region']}, observed {eligible_by_region}")
    if sum(eligible_by_region.values()) != int(expected["eligible_total"]):
        raise TemporalValidationError("Regional eligible counts do not sum to the pinned total")


def exact_id_overlap(current_ids: Iterable[str], historical_ids: set[str]) -> list[str]:
    """Return sorted exact ACC_CODE overlaps; this never implies duplicate events."""
    return sorted({value for value in current_ids if value and value in historical_ids})


def build_transaction(row: dict[str, str], ordinal: int, config: dict[str, Any], mapping: dict[str, Any]) -> dict[str, Any]:
    province = mapping["regions"].get(row.get(PROVINCE_COLUMN, ""))
    if province not in PROVINCES:
        return {"eligible": False, "reason": "outside_three_provinces"}
    month, date_status, parsed_date = parse_2025_date(row.get(FACTOR_COLUMNS["month"]), 2025)
    time_token, time_status, _ = parse_time_bin(row.get(FACTOR_COLUMNS["time"]))
    severity, severity_status, mixed_fatal, mixed_injury = classify_severity(*(row.get(k) for k in COUNT_COLUMNS))
    raw = {
        "time": row.get(FACTOR_COLUMNS["time"]), "road": row.get(FACTOR_COLUMNS["road"]),
        "vehicle": row.get(FACTOR_COLUMNS["vehicle"]), "location": row.get(FACTOR_COLUMNS["location"]),
        "collision": row.get(FACTOR_COLUMNS["collision"]), "cause": row.get(FACTOR_COLUMNS["cause"]),
        "weather": row.get(FACTOR_COLUMNS["weather"]),
    }
    direct = {name: definition.get("values", {}) for name, definition in mapping["factors"].items()}
    categories: dict[str, str | None] = {
        "time": time_token,
        "month": str(month) if month is not None else None,
    }
    for factor in ("road", "vehicle", "location", "collision", "cause", "weather"):
        categories[factor] = map_raw_category(factor, raw[factor], direct.get(factor, {}))
    reasons = []
    if severity is None: reasons.append("unclassified_severity")
    if date_status not in ("valid", "missing"): reasons.append("invalid_occurrence_date")
    if time_status not in ("valid", "missing"): reasons.append("invalid_occurrence_time")
    if categories["road"] is None: reasons.append("missing_required_road")
    if categories["vehicle"] is None: reasons.append("missing_required_vehicle")
    if reasons:
        return {"eligible": False, "reason": ";".join(reasons), "province": province,
                "date_status": date_status, "time_status": time_status, "severity_status": severity_status,
                "occurrence_date": parsed_date}
    items = sorted({value for value in categories.values() if value} | {f"SEVERITY_{severity}"})
    return {
        "eligible": True, "source_year": 2025, "source_file": "accident2025.csv",
        "source_record_number": ordinal, "source_row_id": source_row_id(config["expected_source_sha256"], ordinal),
        "source_event_id": row.get(EVENT_ID_COLUMN) or None, "province": province,
        "occurrence_date": parsed_date, "severity": severity, "items": items,
        "missing_factors": sorted(factor for factor, token in categories.items() if token is None),
        "date_status": date_status, "time_status": time_status,
        "mixed_fatal_outcomes": mixed_fatal, "mixed_injury_outcomes": mixed_injury,
    }


def _sha(path: Path) -> str:
    return sha256_file(path)


def _code_fingerprint() -> str:
    files = (
        Path(__file__),
        ROOT / "src/bda_arm/shared/preprocessing.py",
        ROOT / "stability_aware_extension/src/stability_aware_extension/spark_mining.py",
    )
    digest = hashlib.sha256()
    for path in files:
        digest.update(path.relative_to(ROOT).as_posix().encode("utf-8") + b"\0")
        digest.update(path.read_bytes())
    return digest.hexdigest()


def _resource_observation(settings: dict[str, Any]) -> dict[str, float]:
    try:
        available_kib = next(int(line.split()[1]) for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines() if line.startswith("MemAvailable:"))
    except (OSError, StopIteration, ValueError) as exc:
        raise TemporalValidationError(f"Cannot establish available-memory safety gate: {exc}") from exc
    mem_gib = available_kib / (1024 * 1024)
    disk_gib = shutil.disk_usage(ROOT).free / (1024**3)
    if mem_gib < float(settings["min_available_memory_gib"]):
        raise TemporalValidationError(f"Memory gate failed: {mem_gib:.3f} GiB available")
    if disk_gib < float(settings["min_free_disk_gib"]):
        raise TemporalValidationError(f"Disk gate failed: {disk_gib:.3f} GiB free")
    return {"mem_available_gib_before_run": round(mem_gib, 3), "free_disk_gib_before_run": round(disk_gib, 3)}


def _verify_manifest_entry(root: Path, manifest: dict[str, Any], filename: str) -> None:
    entry = next((x for x in manifest.get("outputs", []) if x.get("path") == filename), None)
    path = root / filename
    if entry is None or not path.is_file() or path.stat().st_size != entry.get("size_bytes") or _sha(path) != entry.get("sha256"):
        raise TemporalValidationError(f"Historical selection output fingerprint mismatch: {filename}")


def _load_frozen_inputs(config: dict[str, Any]) -> tuple[Any, ...]:
    intake_path = ROOT / config["source_intake_manifest"]
    intake = _json(intake_path)
    if intake.get("historical_source_id") != config["historical_source_id"]:
        raise TemporalValidationError("Temporal intake manifest points to a different historical source ID")
    if _sha(ROOT / config["historical_raw_manifest"]) != intake["frozen_historical_manifest_sha256"]:
        raise TemporalValidationError("Frozen 2019-2024 source manifest fingerprint changed")
    intake_entry = next((x for x in intake["sources"] if x["year_label"] == 2025), None)
    if intake_entry and intake_entry.get("filename") != config["source_filename"]:
        raise TemporalValidationError("Intake manifest filename differs from temporal config")
    source_path = ROOT / (intake_entry or {}).get("repository_path", "__missing__")
    if not intake_entry or intake_entry.get("sha256") != config["expected_source_sha256"] or not source_path.is_file() or source_path.stat().st_size != intake_entry["size_bytes"] or _sha(source_path) != config["expected_source_sha256"]:
        raise TemporalValidationError("2025 intake source size/SHA-256 differs from the pinned source manifest")
    raw_manifest = _json(ROOT / config["historical_raw_manifest"])
    if raw_manifest.get("source_id") != config["historical_source_id"]:
        raise TemporalValidationError("Historical source ID differs from temporal config")
    mapping = _json(ROOT / config["category_mapping"])
    if mapping.get("source_id") != config["historical_source_id"]:
        raise TemporalValidationError("Category mapping does not belong to the pinned historical source")
    step11_path = ROOT / "artifacts/manifests" / f"paper_input_{config['step11_artifact_id']}.json"
    step11 = _json(step11_path)
    if step11.get("source_id") != config["historical_source_id"] or step11.get("artifact_id") != config["step11_artifact_id"]:
        raise TemporalValidationError("STEP-11 manifest lineage mismatch")
    vocabulary_path = ROOT / step11["outputs"]["transactions"] / "vocabulary.json"
    vocabulary_entry = next((x for x in step11["data_files"]["transactions"] if x["path"] == "vocabulary.json"), None)
    if vocabulary_entry is None or not vocabulary_path.is_file() or vocabulary_path.stat().st_size != vocabulary_entry["size_bytes"] or _sha(vocabulary_path) != vocabulary_entry["sha256"]:
        raise TemporalValidationError("STEP-11 token vocabulary is missing or fingerprint-mismatched")
    # Verify the indexed data artifacts used to establish the 10,656-row reference population.
    for group in ("categorical", "transactions"):
        base = ROOT / step11["outputs"][group]
        for entry in step11["data_files"][group]:
            artifact = base / entry["path"]
            if not artifact.is_file() or artifact.stat().st_size != entry["size_bytes"] or _sha(artifact) != entry["sha256"]:
                raise TemporalValidationError(f"STEP-11 {group} fingerprint mismatch: {entry['path']}")
    vocabulary = _json(vocabulary_path)
    vocabulary_tokens = {entry["token"] for entry in vocabulary.get("features", [])}
    if not vocabulary_tokens:
        raise TemporalValidationError("STEP-11 feature vocabulary is empty")

    selection_config_path = ROOT / config["selection_config"]
    selection_config = _json(selection_config_path)
    if int(selection_config.get("target_k", 0)) != 25:
        raise TemporalValidationError("Configured historical selection is not the frozen main K=25 method")
    selection_root = ROOT / config["selection_run_root"]
    selection_manifest = _json(selection_root / "run_manifest.json")
    if selection_manifest.get("status") != "PASS" or selection_manifest.get("holdout_evaluation_performed") is not False:
        raise TemporalValidationError("Frozen selection must be a PASS discovery-only run")
    if selection_manifest.get("run_id") != config["selection_run_id"] or selection_manifest.get("config_sha256") != _sha(selection_config_path):
        raise TemporalValidationError("Frozen selection run/config identity mismatch")
    if selection_manifest.get("target_k") != 25:
        raise TemporalValidationError("Frozen main selection manifest does not record target K=25")
    for filename in ("selection_lock.json", "selection_audit.csv", "selection_summary.csv"):
        _verify_manifest_entry(selection_root, selection_manifest, filename)
    lock = _json(selection_root / "selection_lock.json")
    if lock.get("run_id") != config["selection_run_id"] or lock.get("source_id") != config["historical_source_id"]:
        raise TemporalValidationError("Selection lock lineage mismatch")
    if lock.get("step11_artifact_id") != config["step11_artifact_id"]:
        raise TemporalValidationError("Selection lock STEP-11 artifact mismatch")

    eval_config = _json(ROOT / config["historical_evaluation_config"])
    eval_root = ROOT / config["historical_evaluation_root"]
    eval_manifest = _json(eval_root / "run_manifest.json")
    if eval_manifest.get("status") != "PASS" or eval_manifest.get("run_id") != config["historical_evaluation_run_id"] or eval_manifest.get("selection_run_id") != config["selection_run_id"]:
        raise TemporalValidationError("Historical evaluation manifest is not a PASS result for the frozen lock")
    if eval_config.get("selection_run_id") != config["selection_run_id"]:
        raise TemporalValidationError("Historical evaluation config points to a different selection lock")
    if eval_manifest.get("selection_lock_sha256") != _sha(selection_root / "selection_lock.json"):
        raise TemporalValidationError("Historical evaluation was not produced from the current frozen selection lock")
    for name in ("holdout_rule_metrics.csv", "selection_evaluation.csv", "severity_evaluation.csv"):
        entry = next((x for x in eval_manifest.get("outputs", []) if x.get("path") == name), None)
        path = eval_root / name
        if entry is None or not path.is_file() or path.stat().st_size != entry["size_bytes"] or _sha(path) != entry["sha256"]:
            raise TemporalValidationError(f"Historical evaluation output fingerprint mismatch: {name}")
    with (selection_root / "selection_audit.csv").open(encoding="utf-8", newline="") as stream:
        audit = list(csv.DictReader(stream))
    with (eval_root / "holdout_rule_metrics.csv").open(encoding="utf-8", newline="") as stream:
        historical_metrics = list(csv.DictReader(stream))
    with (eval_root / "selection_evaluation.csv").open(encoding="utf-8", newline="") as stream:
        historical_summaries = list(csv.DictReader(stream))
    with (eval_root / "severity_evaluation.csv").open(encoding="utf-8", newline="") as stream:
        historical_severity = list(csv.DictReader(stream))
    return (intake, lock, mapping, historical_metrics,
            {r["fold_id"] + "\0" + r["rule_id"]: r for r in audit}, vocabulary_tokens,
            historical_summaries, historical_severity)


def _check_schema_and_read(path: Path) -> tuple[list[str], list[str]]:
    historical_headers: dict[int, list[str]] = {}
    for year in range(2020, 2025):
        with (ROOT / f"data/raw/trams_2019_2024/accident{year}.csv").open(encoding="utf-8-sig", newline="") as stream:
            historical_headers[year] = next(csv.reader(stream))
    if any(historical_headers[year] != historical_headers[2024] for year in range(2020, 2024)):
        raise TemporalValidationError("Historical 2020-2024 source headers are not identical; no implicit adapter allowed")
    historical_header = historical_headers[2024]
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        header = reader.fieldnames or []
        if len(header) != 38 or len(set(header)) != len(header):
            raise TemporalValidationError(f"2025 header must contain 38 unique columns; observed {len(header)}")
        if header != historical_header:
            raise TemporalValidationError("2025 column names/order differ from the verified 2024 schema; adapter review required")
        required = set(FACTOR_COLUMNS.values()) | set(COUNT_COLUMNS) | {PROVINCE_COLUMN, EVENT_ID_COLUMN, SOURCE_YEAR_COLUMN}
        if not required.issubset(header):
            raise TemporalValidationError(f"2025 source is missing required mapped columns: {sorted(required-set(header))}")
        return header, historical_header


def _historical_ids(year: int, raw_root: Path, source_manifest: dict[str, Any]) -> set[str]:
    entry = next((x for x in source_manifest["sources"] if x["year"] == year), None)
    if entry is None:
        raise TemporalValidationError(f"Historical source manifest has no {year} entry")
    path = ROOT / entry["relative_path"]
    if not path.is_file() or path.stat().st_size != entry["size_bytes"] or _sha(path) != entry["sha256"]:
        raise TemporalValidationError(f"Historical source fingerprint mismatch for {year}")
    if year == 2019:
        return set()
    ids: set[str] = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if EVENT_ID_COLUMN not in (reader.fieldnames or []):
            raise TemporalValidationError(f"Historical {year} is missing ACC_CODE")
        for row in reader:
            value = row.get(EVENT_ID_COLUMN) or ""
            if value:
                ids.add(value)
    return ids


def _scan_source(source_path: Path, config: dict[str, Any], mapping: dict[str, Any], source_manifest: dict[str, Any], historical_audit: dict[str, dict[str, Any]], vocabulary_tokens: set[str]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    headers, _ = _check_schema_and_read(source_path)
    historical_ids: set[str] = set()
    ids_by_year: dict[str, int] = {}
    for year in range(2020, 2025):
        year_ids = _historical_ids(year, ROOT, source_manifest)
        ids_by_year[str(year)] = len(year_ids)
        historical_ids.update(year_ids)
    if not historical_audit:
        raise TemporalValidationError("Frozen selection audit has no candidate rules")
    transactions: list[dict[str, Any]] = []
    all_ids: set[str] = set()
    overlap_rows: list[str] = []
    target_overlap_rows: list[str] = []
    current_event_ids: set[str] = set()
    event_regions: dict[str, set[str]] = defaultdict(set)
    duplicate_event_rows = 0
    noneligible_reason_counts: Counter[str] = Counter()
    excluded_rows = 0
    province_counts: Counter[str] = Counter()
    raw_province_counts: Counter[str] = Counter()
    severity_counts: Counter[tuple[str, str]] = Counter()
    date_status: Counter[str] = Counter()
    time_status: Counter[str] = Counter()
    month_counts: Counter[tuple[str, str]] = Counter()
    raw_month_counts: Counter[tuple[str, str]] = Counter()
    raw_dates: dict[str, list[str]] = defaultdict(list)
    oov_counts: Counter[str] = Counter()
    rows = 0
    with source_path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != headers:
            raise TemporalValidationError("Header changed between schema check and source scan")
        for ordinal, row in enumerate(reader, start=1):
            rows += 1
            if len(row) != len(headers) or None in row:
                raise TemporalValidationError(f"Malformed record width at logical record {ordinal}")
            raw_event_id = row.get(EVENT_ID_COLUMN) or ""
            if raw_event_id:
                if raw_event_id in current_event_ids:
                    duplicate_event_rows += 1
                current_event_ids.add(raw_event_id)
                source_region = mapping["regions"].get(row.get(PROVINCE_COLUMN, ""))
                if source_region in PROVINCES:
                    event_regions[raw_event_id].add(source_region)
            if raw_event_id and raw_event_id in historical_ids:
                overlap_rows.append(hashlib.sha256(raw_event_id.encode("utf-8")).hexdigest())
            if row.get(SOURCE_YEAR_COLUMN) not in ("2025", "2568", "2,025"):
                raise TemporalValidationError(f"Source occurrence-year field mismatch at row {ordinal}: {row.get(SOURCE_YEAR_COLUMN)!r}")
            built = build_transaction(row, ordinal, config, mapping)
            if built.get("province") in PROVINCES:
                region = built["province"]
                raw_province_counts[region] += 1
                date_status[built["date_status"]] += 1
                time_status[built["time_status"]] += 1
                if built.get("occurrence_date"):
                    raw_dates[region].append(built["occurrence_date"])
                    raw_month_counts[(region, built["occurrence_date"][0:7])] += 1
            if not built.get("eligible"):
                reason = built.get("reason") or "unclassified_exclusion"
                noneligible_reason_counts.update(reason.split(";"))
                excluded_rows += 1
            if not built["eligible"]:
                continue
            event_id = built.get("source_event_id")
            if event_id:
                all_ids.add(event_id)
                if event_id in historical_ids:
                    target_overlap_rows.append(hashlib.sha256(event_id.encode("utf-8")).hexdigest())
            province_counts[built["province"]] += 1
            severity_counts[(built["province"], built["severity"])] += 1
            if built.get("occurrence_date"):
                month_counts[(built["province"], built["occurrence_date"][0:7])] += 1
            for token in built["items"]:
                if not token.startswith("SEVERITY_") and token not in vocabulary_tokens:
                    oov_counts[token] += 1
            transactions.append(built)
    expected = config["expected_pre_scoring_counts"]
    eligible_by_region = {region: province_counts[region] for region in PROVINCES}
    validate_expected_counts(rows, eligible_by_region, expected)
    if len(transactions) != int(expected["eligible_total"]):
        raise TemporalValidationError("Transaction materialization row count differs from the regional eligible total")
    if len(target_overlap_rows) != int(expected["overlap_with_historical_acc_code"]):
        raise TemporalValidationError(f"Target-region historical ACC_CODE overlap differs from preflight: expected {expected['overlap_with_historical_acc_code']}, observed {len(target_overlap_rows)}; scoring blocked")
    if target_overlap_rows:
        raise TemporalValidationError("Exact historical ACC_CODE overlap detected; possible leakage must be investigated before scoring")
    if excluded_rows != rows - len(transactions):
        raise TemporalValidationError("Raw source row accounting failed: eligible + excluded rows do not equal parsed records")
    profile = {
        "raw_rows": rows, "header_columns": len(headers), "headers_match_2024_exactly": True,
        "raw_target_rows_by_region": {region: raw_province_counts[region] for region in PROVINCES},
        "eligible_rows": len(transactions), "eligible_by_region": eligible_by_region,
        "raw_target_date_coverage_by_region": {region: {
            "minimum": min(raw_dates[region]) if raw_dates[region] else None,
            "maximum": max(raw_dates[region]) if raw_dates[region] else None,
            "observed_month_count": len({m for (p, m) in raw_month_counts if p == region}),
        } for region in PROVINCES},
        "raw_target_monthly_rows_by_region": [{"province": p, "month": m, "rows": n} for (p, m), n in sorted(raw_month_counts.items())],
        "class_counts_by_region": {region: {sev: severity_counts[(region, sev)] for sev in ("FATAL", "MAJOR", "MINOR")} for region in PROVINCES},
        "monthly_rows_by_region": [{"province": p, "month": m, "rows": n} for (p, m), n in sorted(month_counts.items())],
        "date_status_counts": dict(date_status), "time_status_counts": dict(time_status),
        "noneligible_row_count": excluded_rows,
        "noneligible_reason_counts": {k: v for k, v in sorted(noneligible_reason_counts.items())},
        "historical_acc_code_distinct_counts_by_year": ids_by_year,
        "historical_acc_code_unique_count": len(historical_ids), "exact_historical_id_overlap_rows_all_2025": len(overlap_rows),
        "exact_historical_id_overlap_rows_target_regions": len(target_overlap_rows),
        "2025_acc_code_unique_count_all_rows": len(current_event_ids), "2025_acc_code_duplicate_rows_all_rows": duplicate_event_rows,
        "2025_acc_code_cross_region_groups": sum(len(regions) > 1 for regions in event_regions.values()),
        "2025_eligible_acc_code_unique_count": len(all_ids),
        "overlap_id_sha256": sorted(set(overlap_rows)),
        "target_overlap_id_sha256": sorted(set(target_overlap_rows)),
        "out_of_historical_vocabulary_token_counts": dict(sorted(oov_counts.items())),
    }
    return transactions, profile


def _load_methods(lock: dict[str, Any], audit: dict[str, dict[str, str]]) -> tuple[dict[str, dict[str, list[str]]], dict[str, dict[str, dict[str, Any]]]]:
    methods: dict[str, dict[str, list[str]]] = {}
    candidates: dict[str, dict[str, dict[str, Any]]] = {}
    for fold_id, fold in lock.get("folds", {}).items():
        if fold_id not in FOLD_HOLDOUT:
            raise TemporalValidationError(f"Unexpected historical fold: {fold_id}")
        methods[fold_id] = {}
        selected_ids: set[str] = set()
        for group in METHOD_GROUPS:
            group_values = fold.get(group)
            if not isinstance(group_values, dict):
                raise TemporalValidationError(f"Missing locked selection group: {fold_id}/{group}")
            prefix = "four_method:" if group.startswith("four") else "three_ranker:"
            expected_k_key = "k_eff_four_methods" if group.startswith("four") else "k_eff_three_rankers"
            expected_count = int(fold.get("summary", {}).get(expected_k_key, -1))
            for method, ids in group_values.items():
                method_key = prefix + method
                if len(ids) != len(set(ids)):
                    raise TemporalValidationError(f"Duplicate rule ID in lock {fold_id}/{method_key}")
                if expected_count < 0 or len(ids) != expected_count:
                    raise TemporalValidationError(f"Frozen K_eff count mismatch in lock {fold_id}/{method_key}")
                methods[fold_id][method_key] = list(ids)
                selected_ids.update(ids)
        candidates[fold_id] = {}
        for rid in selected_ids:
            row = audit.get(fold_id + "\0" + rid)
            if row is None:
                raise TemporalValidationError(f"Locked ID absent from selection audit: {fold_id}/{rid}")
            ant, con = json.loads(row["antecedent"]), json.loads(row["consequent"])
            if canonical_rule_id(ant, con) != rid or not 1 <= len(ant) <= 3 or len(ant) != len(set(ant)) or len(con) != 1 or con[0] not in SEVERITY_ITEMS or any(x.startswith("SEVERITY_") for x in ant) or row["severity_label"] != SEVERITY_ITEMS[con[0]]:
                raise TemporalValidationError(f"Invalid or altered frozen rule: {fold_id}/{rid}")
            candidates[fold_id][rid] = {"antecedent": ant, "consequent": con, "severity": row["severity_label"]}
    if set(methods) != set(FOLD_HOLDOUT):
        raise TemporalValidationError("Selection lock must contain all three expected folds")
    return methods, candidates


def _score(transactions: list[dict[str, Any]], methods: dict[str, dict[str, list[str]]], candidates: dict[str, dict[str, dict[str, Any]]], historical: list[dict[str, str]], historical_summaries: list[dict[str, str]], historical_severity: list[dict[str, str]], floor: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    historic_map = {(row["fold_id"], row["rule_id"]): row for row in historical}
    historic_summary = {(row["fold_id"], row["method"]): row for row in historical_summaries}
    historic_severity_map = {(row["fold_id"], row["method"], row["severity_label"]): row for row in historical_severity}
    detail: list[dict[str, Any]] = []
    summaries: list[dict[str, Any]] = []
    severity_summaries: list[dict[str, Any]] = []
    comparisons: list[dict[str, Any]] = []
    for fold_id, holdout in FOLD_HOLDOUT.items():
        region_rows = [row for row in transactions if row["province"] == holdout]
        n = len(region_rows)
        if n == 0: raise TemporalValidationError(f"No eligible 2025 rows for {holdout}")
        if any(row.get("holdout_region") != holdout for row in historical if row.get("fold_id") == fold_id):
            raise TemporalValidationError(f"Historical holdout-region linkage mismatch for {fold_id}")
        id_candidates = candidates[fold_id]
        values: dict[str, dict[str, Any]] = {}
        for rid, candidate in id_candidates.items():
            ant = set(candidate["antecedent"]); rhs = candidate["consequent"][0]
            a = y = j = 0
            for row in region_rows:
                itemset = set(row["items"])
                has_a = ant.issubset(itemset); has_y = rhs in itemset
                a += int(has_a); y += int(has_y); j += int(has_a and has_y)
            value = metric_status(n, a, y, j, floor)
            values[rid] = value
            hist = historic_map.get((fold_id, rid))
            if hist is None:
                raise TemporalValidationError(f"No historical same-fold metric for locked rule {fold_id}/{rid}")
            detail.append({"fold_id": fold_id, "holdout_region": holdout, "rule_id": rid,
                           "antecedent": json.dumps(candidate["antecedent"], ensure_ascii=False),
                           "consequent": rhs, "severity": candidate["severity"], "n_2025": n,
                           **value, "historical_support": float(hist["support"]),
                           "historical_confidence": float(hist["confidence"]) if hist["confidence"] not in ("", "null") else None,
                           "historical_lift": float(hist["lift"]) if hist["lift"] not in ("", "null") else None})
        for method, ids in methods[fold_id].items():
            selected = [values[rid] for rid in ids]
            retained = sum(row["retained"] for row in selected)
            evaluable = sum(row["evaluable"] for row in selected)
            defined = [values[rid] for rid in ids if values[rid]["evaluable"]]
            old = historic_summary.get((fold_id, method))
            if old is None:
                raise TemporalValidationError(f"Historical same-fold method summary missing: {fold_id}/{method}")
            summaries.append({"fold_id": fold_id, "holdout_region": holdout, "method": method,
                              "selected_count": len(ids), "k_eff_denominator": len(ids),
                              "retained_count": retained, "retention_fraction": retained / len(ids) if ids else None,
                              "historical_retained_count": int(old["retained_count"]),
                              "historical_retention_fraction": float(old["retention_fraction_of_k_eff"]) if old["retention_fraction_of_k_eff"] not in ("", "null") else None,
                              "retention_fraction_delta": (retained / len(ids) - float(old["retention_fraction_of_k_eff"])) if ids and old["retention_fraction_of_k_eff"] not in ("", "null") else None,
                              "historical_mean_support": float(old["mean_holdout_support"]) if old["mean_holdout_support"] not in ("", "null") else None,
                              "historical_mean_confidence": float(old["mean_holdout_confidence"]) if old["mean_holdout_confidence"] not in ("", "null") else None,
                              "historical_mean_lift": float(old["mean_holdout_lift"]) if old["mean_holdout_lift"] not in ("", "null") else None,
                              "mean_2025_support": sum(values[rid]["support"] for rid in ids) / len(ids) if ids else None,
                              "mean_2025_confidence": sum(r["confidence"] for r in defined) / len(defined) if defined else None,
                              "mean_2025_lift": sum(r["lift"] for r in defined) / len(defined) if defined else None,
                              "mean_support_delta": (sum(values[rid]["support"] for rid in ids) / len(ids) - float(old["mean_holdout_support"])) if ids and old["mean_holdout_support"] not in ("", "null") else None,
                              "mean_confidence_delta": (sum(r["confidence"] for r in defined) / len(defined) - float(old["mean_holdout_confidence"])) if defined and old["mean_holdout_confidence"] not in ("", "null") else None,
                              "mean_lift_delta": (sum(r["lift"] for r in defined) / len(defined) - float(old["mean_holdout_lift"])) if defined and old["mean_holdout_lift"] not in ("", "null") else None,
                              "evaluable_count": evaluable, "eligible_2025_rows": n,
                              "antecedent_coverage_any_selected": sum(any(set(candidates[fold_id][rid]["antecedent"]).issubset(set(r["items"])) for rid in ids) for r in region_rows) / n,
                              "status": "PASS" if ids else "INFEASIBLE_EMPTY_SELECTION"})
            severity_groups = sorted({candidates[fold_id][rid]["severity"] for rid in ids})
            for severity in severity_groups:
                sev_ids = [rid for rid in ids if candidates[fold_id][rid]["severity"] == severity]
                severity_summaries.append({"fold_id": fold_id, "holdout_region": holdout, "method": method,
                                           "severity": severity, "selected_count": len(sev_ids),
                                           "retained_count": sum(values[rid]["retained"] for rid in sev_ids),
                                           "evaluable_count": sum(values[rid]["evaluable"] for rid in sev_ids),
                                           "eligible_2025_rows": n,
                                           "historical_retained_count": int(historic_severity_map[(fold_id, method, severity)]["retained_count"]) if (fold_id, method, severity) in historic_severity_map else 0,
                                           "historical_selected_count": int(historic_severity_map[(fold_id, method, severity)]["selected_count"]) if (fold_id, method, severity) in historic_severity_map else 0})
            for rid in ids:
                hist = historic_map[(fold_id, rid)]; cur = values[rid]
                comparisons.append({"fold_id": fold_id, "holdout_region": holdout, "method": method,
                                    "rule_id": rid, "severity": candidates[fold_id][rid]["severity"],
                                    "historical_retained": hist["retained"], "temporal_2025_retained": cur["retained"],
                                    "historical_support": hist["support"], "support_2025": cur["support"],
                                    "support_delta": cur["support"] - float(hist["support"]),
                                    "historical_confidence": hist["confidence"], "confidence_2025": cur["confidence"],
                                    "confidence_delta": None if cur["confidence"] is None or hist["confidence"] in ("", "null") else cur["confidence"] - float(hist["confidence"]),
                                    "historical_lift": hist["lift"], "lift_2025": cur["lift"],
                                    "lift_delta": None if cur["lift"] is None or hist["lift"] in ("", "null") else cur["lift"] - float(hist["lift"])})
    return detail, summaries, severity_summaries, comparisons


def _make_figures(output: Path, summaries: list[dict[str, Any]], profile: dict[str, Any]) -> list[Path]:
    mpl_cache = Path(tempfile.gettempdir()) / "bda-matplotlib-cache"
    mpl_cache.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR", str(mpl_cache))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    files=[]
    plt.rcParams.update({"figure.dpi": 140, "font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
    rows = [r for r in summaries if r["method"].startswith("four_method:")]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    methods = sorted({r["method"].split(":",1)[1] for r in rows})
    regions = ["BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA"]
    width=0.8/max(1,len(methods)); x=list(range(len(regions)))
    for i,m in enumerate(methods):
        values=[next((r["retention_fraction"] for r in rows if r["holdout_region"]==p and r["method"]=="four_method:"+m),0) for p in regions]
        ax.bar([v+(i-(len(methods)-1)/2)*width for v in x],values,width,label=m.replace("_"," "))
    ax.set_xticks(x, [p.replace("_"," ") for p in regions]); ax.set_ylim(0,1); ax.set_ylabel("Retained rules / locked K_eff")
    ax.set_title("Frozen K=25 rule retention on 2025 eligible records"); ax.legend(frameon=False,fontsize=8,ncol=2); ax.grid(axis="y",alpha=.2)
    p=output/"retention_by_region_method.png"; fig.tight_layout(); fig.savefig(p,bbox_inches="tight"); plt.close(fig); files.append(p)
    fig,axes=plt.subplots(1,3,figsize=(14,4.4),sharey=True)
    for ax,region in zip(axes,regions,strict=True):
        selected=[r for r in rows if r["holdout_region"]==region]
        labels=_method_plot_labels(methods)
        old=[next((r["historical_retention_fraction"] for r in selected if r["method"]=="four_method:"+m),0) for m in methods]
        new=[next((r["retention_fraction"] for r in selected if r["method"]=="four_method:"+m),0) for m in methods]
        x=list(range(len(methods))); w=.36
        ax.bar([i-w/2 for i in x],old,w,label="Historical holdout",color="#527da8")
        ax.bar([i+w/2 for i in x],new,w,label="2025",color="#d18b32")
        ax.set_xticks(x,labels,fontsize=7); ax.set_title(region.replace("_"," ")); ax.set_ylim(0,1); ax.grid(axis="y",alpha=.2)
    axes[0].set_ylabel("Retained / locked K_eff")
    axes[-1].legend(frameon=False,fontsize=8)
    fig.suptitle("Frozen rule retention: historical holdout versus temporal 2025")
    p=output/"historical_vs_2025_retention.png"; fig.tight_layout(); fig.savefig(p,bbox_inches="tight"); plt.close(fig); files.append(p)
    month_rows=profile["monthly_rows_by_region"]
    fig,ax=plt.subplots(figsize=(10,4.2))
    for region in PROVINCES:
        vals={r["month"]:r["rows"] for r in month_rows if r["province"]==region}
        xs=[f"2025-{m:02d}" for m in range(1,13)]; ax.plot(xs,[vals.get(m,0) for m in xs],marker="o",label=region.replace("_"," "))
    ax.set_ylabel("Eligible source-record count"); ax.set_title("Monthly eligible records by province (2025)"); ax.tick_params(axis="x",rotation=45); ax.legend(frameon=False); ax.grid(alpha=.2)
    p=output/"monthly_eligible_records.png"; fig.tight_layout(); fig.savefig(p,bbox_inches="tight"); plt.close(fig); files.append(p)
    return files


def _method_plot_labels(methods: list[str]) -> list[str]:
    """Format method names already stripped of their group prefix."""
    return [method.replace("_", "\n") for method in methods]


def _assert_rows_match(actual_rows: list[dict[str, str]], expected_rows: list[dict[str, Any]], keys: tuple[str, ...], label: str) -> None:
    actual = {tuple(row[key] for key in keys): row for row in actual_rows}
    expected = {tuple(str(row[key]) for key in keys): row for row in expected_rows}
    if len(actual) != len(actual_rows) or set(actual) != set(expected):
        raise TemporalValidationError(f"{label} row keys/count do not match recomputed frozen-rule outputs")
    for key, exp in expected.items():
        got = actual[key]
        for field, value in exp.items():
            observed = got.get(field, "")
            if value is None:
                if observed not in ("", "null", "None"):
                    raise TemporalValidationError(f"{label} {key}/{field} should be undefined")
            elif isinstance(value, bool):
                if observed != str(value):
                    raise TemporalValidationError(f"{label} {key}/{field} boolean mismatch")
            elif isinstance(value, (int, float)):
                try:
                    numeric = float(observed)
                except (TypeError, ValueError) as exc:
                    raise TemporalValidationError(f"{label} {key}/{field} is not numeric") from exc
                if not math.isclose(numeric, float(value), rel_tol=1e-10, abs_tol=1e-12):
                    raise TemporalValidationError(f"{label} {key}/{field} numeric mismatch")
            elif str(observed) != str(value):
                raise TemporalValidationError(f"{label} {key}/{field} value mismatch")


def finalize_existing(run_id: str, config_path: Path) -> dict[str, Any]:
    """Validate owner-generated partial outputs and add only missing figures/manifest.

    This finalizer does not rescan source rows for scoring or alter existing result
    files. It recomputes metrics from the already materialized transaction CSV as
    an integrity check, then adds missing figures and the final manifest.
    """
    config = _json(config_path)
    expected_prefix = f"temporal-2025-v1-{config['expected_source_sha256'][:12]}-cfg-{_sha(config_path)[:10]}-code-"
    if not run_id.startswith(expected_prefix):
        raise TemporalValidationError("Partial run ID does not match the pinned source/configuration")
    output_root = ROOT / config["output_root"] / run_id
    if not output_root.is_dir():
        raise TemporalValidationError(f"Partial run directory does not exist: {output_root}")
    manifest_path = output_root / "run_manifest.json"
    if manifest_path.exists():
        raise TemporalValidationError("A run manifest already exists; refusing to overwrite it")
    intake, lock, mapping, historical, audit, vocabulary, historical_summaries, historical_severity = _load_frozen_inputs(config)
    profile = _json(output_root / "schema_coverage_audit.json")
    expected_counts = config["expected_pre_scoring_counts"]
    if profile.get("raw_rows") != expected_counts["raw_rows"] or profile.get("eligible_by_region") != expected_counts["eligible_by_region"] or profile.get("eligible_rows") != expected_counts["eligible_total"]:
        raise TemporalValidationError("Partial run schema/coverage audit differs from verified preflight counts")
    if profile.get("headers_match_2024_exactly") is not True or profile.get("exact_historical_id_overlap_rows_target_regions") != 0:
        raise TemporalValidationError("Partial run schema or event-ID leakage gate did not pass")
    with (output_root / "transactions_2025_eligible.csv").open(encoding="utf-8", newline="") as stream:
        transaction_csv = list(csv.DictReader(stream))
    if len(transaction_csv) != int(expected_counts["eligible_total"]):
        raise TemporalValidationError("Partial transaction CSV row count differs from the pinned eligible population")
    source_manifest = _json(ROOT / config["historical_raw_manifest"])
    historical_ids: set[str] = set()
    ids_by_year: dict[str, int] = {}
    for year in range(2019, 2025):
        year_ids = _historical_ids(year, ROOT, source_manifest)
        if year != 2019:
            ids_by_year[str(year)] = len(year_ids)
            historical_ids.update(year_ids)
    transactions: list[dict[str, Any]] = []
    source_ids: set[str] = set()
    counts_by_region = Counter()
    target_event_ids: set[str] = set()
    for row in transaction_csv:
        if row["province"] not in PROVINCES or not row["date"].startswith("2025-"):
            raise TemporalValidationError("Materialized row has invalid province or occurrence year")
        if row["source_row_id"] in source_ids:
            raise TemporalValidationError("Materialized source_row_id is not unique")
        source_ids.add(row["source_row_id"])
        if row["source_event_id"]:
            target_event_ids.add(row["source_event_id"])
        items = json.loads(row["items"])
        if items != sorted(set(items)) or sum(item.startswith("SEVERITY_") for item in items) != 1:
            raise TemporalValidationError("Materialized transaction item order/uniqueness/severity invariant failed")
        severity = next(item for item in items if item.startswith("SEVERITY_"))
        if row["severity"] != severity.removeprefix("SEVERITY_"):
            raise TemporalValidationError("Materialized severity label disagrees with its class token")
        counts_by_region[row["province"]] += 1
        transactions.append({"province": row["province"], "items": items})
    if {region: counts_by_region[region] for region in PROVINCES} != expected_counts["eligible_by_region"]:
        raise TemporalValidationError("Materialized transaction region counts differ from the preflight")
    if ids_by_year != profile.get("historical_acc_code_distinct_counts_by_year") or len(historical_ids) != profile.get("historical_acc_code_unique_count"):
        raise TemporalValidationError("Historical ACC_CODE provenance counts differ from the materialized audit")
    overlaps = exact_id_overlap(target_event_ids, historical_ids)
    if overlaps or profile.get("exact_historical_id_overlap_rows_target_regions") != 0:
        raise TemporalValidationError("Historical ACC_CODE overlap gate failed during output finalization")

    methods, candidates = _load_methods(lock, audit)
    expected_detail, expected_summary, expected_severity, expected_comparison = _score(
        transactions, methods, candidates, historical, historical_summaries, historical_severity, config["metrics"]
    )
    read_csv = lambda filename: list(csv.DictReader((output_root / filename).open(encoding="utf-8", newline="")))
    _assert_rows_match(read_csv("rule_metrics_2025.csv"), expected_detail, ("fold_id", "rule_id"), "Rule metrics")
    _assert_rows_match(read_csv("method_summary_2025.csv"), expected_summary, ("fold_id", "method"), "Method summary")
    _assert_rows_match(read_csv("severity_summary_2025.csv"), expected_severity, ("fold_id", "method", "severity"), "Severity summary")
    _assert_rows_match(read_csv("historical_vs_2025.csv"), expected_comparison, ("fold_id", "method", "rule_id"), "Historical comparison")
    _assert_rows_match(read_csv("method_comparison_historical_vs_2025.csv"), expected_summary, ("fold_id", "method"), "Method comparison")

    with tempfile.TemporaryDirectory(prefix="bda-temporal-2025-figures-") as temp_dir:
        generated = _make_figures(Path(temp_dir), expected_summary, profile)
        for figure in generated:
            existing = output_root / figure.name
            if existing.exists():
                if not _is_valid_png(existing):
                    raise TemporalValidationError(f"Existing figure is not a valid PNG: {existing.name}")
                continue
            if not _is_valid_png(figure):
                raise TemporalValidationError(f"Generated figure is not a valid PNG: {figure.name}")
            shutil.copy2(figure, existing)

    config_sha = _sha(config_path)
    manifest: dict[str, Any] = {
        "status": "PASS",
        "step_id": "BDA-EXT-TEMP-STEP-02B",
        "experiment": "A_2025_TEMPORAL_VALIDATION",
        "completion_mode": "verified_finalization_of_owner_generated_partial_outputs",
        "run_id": run_id,
        "initial_run_code_fingerprint_prefix": run_id.rsplit("-code-", 1)[-1],
        "source_sha256": config["expected_source_sha256"],
        "source_intake_manifest_sha256": _sha(ROOT / config["source_intake_manifest"]),
        "historical_source_id": config["historical_source_id"],
        "step11_artifact_id": config["step11_artifact_id"],
        "selection_run_id": config["selection_run_id"],
        "selection_manifest_sha256": _sha(ROOT / config["selection_run_root"] / "run_manifest.json"),
        "selection_lock_sha256": _sha(ROOT / config["selection_run_root"] / "selection_lock.json"),
        "historical_evaluation_run_id": config["historical_evaluation_run_id"],
        "historical_evaluation_manifest_sha256": _sha(ROOT / config["historical_evaluation_root"] / "run_manifest.json"),
        "config_sha256": config_sha,
        "finalization_code_sha256": _code_fingerprint(),
        "category_mapping_sha256": _sha(ROOT / config["category_mapping"]),
        "metrics": config["metrics"],
        "population": {"unresampled": True, "rows": len(transactions), "by_region": dict(counts_by_region)},
        "validation": {"source_fingerprint": "PASS", "schema_coverage": "PASS", "eligible_rows": "PASS",
                       "lock_membership": "PASS", "rule_metrics_recomputed": "PASS", "historical_linkage": "PASS",
                       "method_summary": "PASS", "severity_summary": "PASS", "comparison": "PASS",
                       "target_acc_code_overlap": 0, "figure_files": "PASS"},
        "outputs": [],
    }
    output_files = sorted(path for path in output_root.iterdir() if path.is_file() and path.name != "run_manifest.json")
    manifest["outputs"] = [{"path": path.name, "size_bytes": path.stat().st_size, "sha256": _sha(path)} for path in output_files]
    temp_manifest = output_root / ".run_manifest.json.tmp"
    _write_json(temp_manifest, manifest)
    os.replace(temp_manifest, manifest_path)
    print("STATUS=PASS")
    print("FINALIZATION=PASS; NO_SOURCE_SCORING_RERUN")
    print(f"RUN_ID={run_id}")
    print(f"OUTPUT_DIR={output_root}")
    print(f"OUTPUT_FILES={len(manifest['outputs'])}")
    return {"run_id": run_id, "output_dir": output_root, "manifest": manifest_path}


def _is_valid_png(path: Path) -> bool:
    try:
        header = path.read_bytes()[:24]
        return (len(header) == 24 and header[:8] == b"\x89PNG\r\n\x1a\n"
                and header[12:16] == b"IHDR"
                and int.from_bytes(header[16:20], "big") > 0
                and int.from_bytes(header[20:24], "big") > 0)
    except OSError:
        return False


def run(config_path: Path) -> dict[str, Any]:
    started=time.monotonic()
    config=_json(config_path)
    if config.get("config_id") != "temporal-validation-2025-v1": raise TemporalValidationError("Unexpected temporal config ID")
    resource_observation = _resource_observation(config["execution"])
    source_path=ROOT/"data/raw/trams_2019_2024/accident2025.csv"
    intake,lock,mapping,historical,audit,vocabulary_tokens,historical_summaries,historical_severity=_load_frozen_inputs(config)
    raw_manifest=_json(ROOT/config["historical_raw_manifest"])
    transactions,profile=_scan_source(source_path,config,mapping,raw_manifest,audit,vocabulary_tokens)
    methods,candidates=_load_methods(lock,audit)
    detail,summaries,severity_summaries,comparisons=_score(transactions,methods,candidates,historical,historical_summaries,historical_severity,config["metrics"])
    config_sha=_sha(config_path); code_sha=_code_fingerprint()
    run_id=f"temporal-2025-v1-{config['expected_source_sha256'][:12]}-cfg-{config_sha[:10]}-code-{code_sha[:10]}"
    root=ROOT/config["output_root"]/run_id
    if root.exists(): raise TemporalValidationError(f"Refusing to overwrite existing run: {root}")
    root.mkdir(parents=True)
    transaction_rows=[{"source_row_id":r["source_row_id"],"source_event_id":r["source_event_id"],"province":r["province"],"date":r["occurrence_date"],"severity":r["severity"],"items":json.dumps(r["items"],ensure_ascii=False,separators=(",",":")),"missing_factors":json.dumps(r["missing_factors"],ensure_ascii=False)} for r in transactions]
    _write_csv(root/"transactions_2025_eligible.csv",transaction_rows)
    _write_csv(root/"rule_metrics_2025.csv",detail)
    _write_csv(root/"method_summary_2025.csv",summaries)
    _write_csv(root/"severity_summary_2025.csv",severity_summaries)
    _write_csv(root/"historical_vs_2025.csv",comparisons)
    _write_csv(root/"method_comparison_historical_vs_2025.csv",summaries)
    _write_json(root/"schema_coverage_audit.json",profile)
    figs=_make_figures(root,summaries,profile)
    run_manifest={"status":"PASS","step_id":"BDA-EXT-TEMP-STEP-02B","experiment":"A_2025_TEMPORAL_VALIDATION","run_id":run_id,
        "source_sha256":config["expected_source_sha256"],"source_intake_manifest_sha256":_sha(ROOT/config["source_intake_manifest"]),
        "historical_source_id":config["historical_source_id"],"step11_artifact_id":config["step11_artifact_id"],
        "selection_run_id":config["selection_run_id"],"selection_manifest_sha256":_sha(ROOT/config["selection_run_root"]/"run_manifest.json"),
        "selection_lock_sha256":_sha(ROOT/config["selection_run_root"]/"selection_lock.json"),
        "historical_evaluation_run_id":config["historical_evaluation_run_id"],"config_sha256":config_sha,"code_sha256":code_sha,
        "category_mapping_sha256":_sha(ROOT/config["category_mapping"]),
        "step11_manifest_sha256":_sha(ROOT/"artifacts/manifests"/f"paper_input_{config['step11_artifact_id']}.json"),
        "historical_evaluation_manifest_sha256":_sha(ROOT/config["historical_evaluation_root"]/"run_manifest.json"),
        "claim":"frozen independent reconstruction temporal validation; not author-exact reproduction",
        "metrics":config["metrics"],"population":{"unresampled":True,"rows":len(transactions),"by_region":profile["eligible_by_region"]},
        "resource_observations":resource_observation,
        "status_checks":{"schema_match":True,"source_hash_match":True,"historical_acc_code_overlap":0,"frozen_lock_integrity":True,"row_accounting":True},
        "elapsed_seconds":round(time.monotonic()-started,3),"outputs":[]}
    _write_json(root/"run_manifest.json",run_manifest)
    files=sorted(x for x in root.iterdir() if x.is_file() and x.name!="run_manifest.json")
    run_manifest["outputs"]=[{"path":p.name,"size_bytes":p.stat().st_size,"sha256":_sha(p)} for p in files]
    run_manifest["status"]="PASS"
    _write_json(root/"run_manifest.json",run_manifest)
    print("STATUS=PASS")
    print(f"RUN_ID={run_id}")
    print(f"OUTPUT_DIR={root}")
    print("ELIGIBLE_COUNTS="+json.dumps(profile["eligible_by_region"],sort_keys=True))
    print(f"RULE_METRIC_ROWS={len(detail)} METHOD_SUMMARY_ROWS={len(summaries)}")
    print(f"FIGURES={','.join(p.name for p in figs)}")
    return {"run_id":run_id,"output_dir":root,"profile":profile}


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",default="stability_aware_extension/configs/temporal_2025_v1.json")
    parser.add_argument("--finalize-existing", metavar="RUN_ID", help="Validate and finalize an existing partial owner run without rescoring source rows")
    parser.add_argument("--debug", action="store_true", help="Print traceback details for a failed command")
    args=parser.parse_args()
    try:
        if args.finalize_existing:
            finalize_existing(args.finalize_existing, ROOT/args.config)
        else:
            run(ROOT/args.config)
    except Exception as exc:
        print("STATUS=FAIL",file=sys.stderr); print(f"ERROR={type(exc).__name__}: {exc}",file=sys.stderr)
        if args.debug:
            traceback.print_exc()
        return 2
    return 0


if __name__=="__main__":
    raise SystemExit(main())
