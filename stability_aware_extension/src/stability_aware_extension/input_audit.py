"""Read-only validation and regional fold manifests for STEP-11 transactions."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[3]
SEVERITIES = {"FATAL", "MAJOR", "MINOR"}
REGIONS = {"BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA"}


class AuditError(RuntimeError):
    """Raised when upstream evidence cannot support a valid fold audit."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_rule_items(items: Iterable[str], severity: str) -> tuple[str, ...]:
    """Validate an item array without rewriting its semantic values."""
    values = list(items)
    if not values or any(not isinstance(value, str) or not value for value in values):
        raise AuditError("Transaction items must be nonempty strings")
    if len(values) != len(set(values)):
        raise AuditError("Transaction contains duplicate item tokens")
    labels = [value.removeprefix("SEVERITY_") for value in values if value.startswith("SEVERITY_")]
    if len(labels) != 1 or labels[0] != severity or severity not in SEVERITIES:
        raise AuditError("Transaction must contain exactly its matching severity item")
    return tuple(sorted(values))


def make_region_folds(regions: Iterable[str]) -> list[dict[str, Any]]:
    """Return deterministic leave-one-region-out folds for exactly three regions."""
    values = sorted(set(regions))
    if set(values) != REGIONS:
        raise AuditError(f"Expected exactly the configured three regions, received {values}")
    return [
        {
            "fold_id": f"holdout_{held.lower()}",
            "discovery_regions": [region for region in values if region != held],
            "holdout_region": held,
        }
        for held in values
    ]


def validate_fold_records(records: Iterable[dict[str, Any]], expected_region_counts: dict[str, int]) -> dict[str, Any]:
    """Validate small synthetic records or sampled records using the shared contract."""
    rows = list(records)
    ids: set[str] = set()
    region_counts: Counter[str] = Counter()
    class_counts: Counter[tuple[str, str]] = Counter()
    missing_factor_counts: Counter[str] = Counter()
    event_regions: dict[str, set[str]] = defaultdict(set)
    duplicate_event_rows = 0
    for row in rows:
        row_id = row.get("source_row_id")
        region = row.get("region")
        severity = row.get("severity_label")
        if not isinstance(row_id, str) or not row_id:
            raise AuditError("Missing source_row_id")
        if row_id in ids:
            raise AuditError(f"Duplicate source_row_id {row_id}")
        ids.add(row_id)
        if region not in REGIONS or severity not in SEVERITIES:
            raise AuditError("Unexpected region or severity label")
        canonical_rule_items(row.get("items", []), severity)
        region_counts[region] += 1
        class_counts[(region, severity)] += 1
        missing = row.get("missing_factors") or []
        for factor in missing:
            missing_factor_counts[str(factor)] += 1
        event_id = row.get("source_event_id")
        if event_id:
            event_regions[str(event_id)].add(region)
    for row in rows:
        event_id = row.get("source_event_id")
        if event_id and sum(1 for other in rows if other.get("source_event_id") == event_id) > 1:
            duplicate_event_rows += 1
    cross_region_events = sorted(event_id for event_id, seen in event_regions.items() if len(seen) > 1)
    return {
        "row_count": len(rows),
        "region_counts": dict(sorted(region_counts.items())),
        "class_counts": {
            region: {severity: class_counts[(region, severity)] for severity in sorted(SEVERITIES)}
            for region in sorted(REGIONS)
        },
        "missing_factor_counts": dict(sorted(missing_factor_counts.items())),
        "duplicate_event_id_rows": duplicate_event_rows,
        "cross_region_duplicate_event_ids": cross_region_events,
        "folds": make_region_folds(region_counts),
        "status": "PASS" if dict(region_counts) == expected_region_counts and not cross_region_events else "FAIL",
    }


def _load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as stream:
        return json.load(stream)


def _resolve_config(config_file: Path) -> tuple[dict[str, Any], Path]:
    config = _load_json(config_file)
    root = ROOT
    raw_manifest_path = root / config["raw_manifest"]
    step11_manifest_path = root / config["step11_manifest"]
    raw_manifest = _load_json(raw_manifest_path)
    step11 = _load_json(step11_manifest_path)
    if raw_manifest["source_id"] != config["source_id"] or step11["source_id"] != config["source_id"]:
        raise AuditError("Configured source ID differs from an upstream manifest")
    if step11["artifact_id"] != config["step11_artifact_id"]:
        raise AuditError("STEP-11 artifact ID differs from the approved configuration")
    if step11["validation_status"] != "PREPROCESSING_VALIDATED; PAPER_METHOD_EQUIVALENCE_BLOCKED":
        raise AuditError("STEP-11 validation status is not the expected audited status")
    if step11["row_counts"]["item_array_records"] != config["expected_rows"]:
        raise AuditError("STEP-11 item-array row count differs from the configured population")
    if step11["row_counts"]["selected_province_records"] != config["expected_categorical_rows"]:
        raise AuditError("STEP-11 categorical row count differs from the configured selected-record population")
    if step11["outputs"]["transactions"] + "/items" != config["items_path"]:
        raise AuditError("Configured item-array path differs from the STEP-11 manifest")
    if step11["outputs"]["categorical"] + "/records" != config["categorical_path"]:
        raise AuditError("Configured categorical path differs from the STEP-11 manifest")
    for source in raw_manifest["sources"]:
        source_path = root / source["relative_path"]
        if source_path.stat().st_size != source["size_bytes"] or sha256_file(source_path) != source["sha256"]:
            raise AuditError(f"Raw source fingerprint mismatch for {source['filename']}")
    for kind in ("transactions", "categorical"):
        artifact_root = root / step11["outputs"][kind]
        for entry in step11["data_files"][kind]:
            artifact_path = artifact_root / entry["path"]
            if artifact_path.stat().st_size != entry["size_bytes"] or sha256_file(artifact_path) != entry["sha256"]:
                raise AuditError(f"STEP-11 {kind} fingerprint mismatch: {entry['path']}")
    return config, step11_manifest_path


def _spark_session(settings: dict[str, Any]):
    from pyspark.sql import SparkSession

    return (
        SparkSession.builder.appName("BDA-EXT-STEP-02-input-audit")
        .master(settings["master"])
        .config("spark.driver.memory", settings["driver_memory"])
        .config("spark.sql.shuffle.partitions", str(settings["shuffle_partitions"]))
        .config("spark.ui.enabled", "false")
        .config("spark.sql.warehouse.dir", "/tmp/bda-extension-spark-warehouse")
        .getOrCreate()
    )


def audit_inputs(config_path: Path, output_dir: Path | None = None) -> dict[str, Any]:
    """Audit the existing item/categorical Parquet and write versioned summaries."""
    config, manifest_path = _resolve_config(config_path)
    output_root = output_dir or (ROOT / config["output_root"])
    input_hash = hashlib.sha256((config["source_id"] + config["step11_artifact_id"] + sha256_file(config_path)).encode()).hexdigest()[:16]
    run_id = f"input-audit-{config['config_id']}-{input_hash}"
    run_root = output_root / run_id
    if run_root.exists():
        raise AuditError(f"Refusing to overwrite existing audit directory {run_root}")
    settings = config["spark"]
    disk = __import__("shutil").disk_usage(ROOT).free / (1024**3)
    memory_text = Path("/proc/meminfo").read_text(encoding="ascii")
    available_kib = int(next(line.split()[1] for line in memory_text.splitlines() if line.startswith("MemAvailable:")))
    available_gib = available_kib / (1024**2)
    if available_gib < settings["min_available_memory_gib"] or disk < settings["min_free_disk_gib"]:
        raise AuditError(f"Resource gate failed: MemAvailable={available_gib:.2f} GiB, free_disk={disk:.2f} GiB")

    raw = _load_json(ROOT / config["raw_manifest"])
    step11 = _load_json(manifest_path)
    spark = _spark_session(settings)
    try:
        items_path = ROOT / config["items_path"]
        categorical_path = ROOT / config["categorical_path"]
        items = spark.read.parquet(str(items_path))
        categorical = spark.read.parquet(str(categorical_path))
        item_columns = set(items.columns)
        required_item_columns = {"source_id", "source_row_id", "source_event_id", "source_year", "region", "severity_label", "items"}
        if not required_item_columns <= item_columns:
            raise AuditError(f"Item schema missing {sorted(required_item_columns - item_columns)}")
        categorical_columns = set(categorical.columns)
        required_categorical = {"source_id", "source_row_id", "source_event_id", "source_year", "region", "severity_label", "missing_factors_json"}
        if not required_categorical <= categorical_columns:
            raise AuditError(f"Categorical schema missing {sorted(required_categorical - categorical_columns)}")

        from pyspark.sql import functions as F

        item_count = items.count()
        categorical_count = categorical.count()
        by_region = {row["region"]: row["count"] for row in items.groupBy("region").count().collect()}
        by_class = [row.asDict() for row in items.groupBy("region", "severity_label").count().orderBy("region", "severity_label").collect()]
        bad_rows = items.where(
            F.col("source_id").isNull() | (F.col("source_id") != config["source_id"]) |
            F.col("source_row_id").isNull() | F.col("region").isNull() | F.col("severity_label").isNull() |
            (~F.col("region").isin(sorted(REGIONS))) |
            (~F.col("severity_label").isin(sorted(SEVERITIES))) |
            F.col("items").isNull() | (F.size("items") == 0) |
            (F.size("items") != F.size(F.array_distinct("items"))) |
            (F.size(F.filter("items", lambda x: x.startswith("SEVERITY_"))) != 1) |
            (~F.array_contains("items", F.concat(F.lit("SEVERITY_"), F.col("severity_label"))))
        ).limit(20).collect()
        duplicate_ids = items.groupBy("source_row_id").count().where(F.col("count") != 1).limit(20).collect()
        # Explicit anti-joins test populations without collecting transaction data.
        item_only = items.select("source_row_id").join(categorical.select("source_row_id"), "source_row_id", "left_anti").count()
        categorical_only = categorical.select("source_row_id").join(items.select("source_row_id"), "source_row_id", "left_anti").count()
        duplicate_event_groups = (items.where(F.col("source_event_id").isNotNull() & (F.col("source_event_id") != ""))
                                  .groupBy("source_event_id").agg(F.count("*").alias("rows"), F.countDistinct("region").alias("regions"))
                                  .where(F.col("rows") > 1))
        duplicate_event_summary = duplicate_event_groups.agg(
            F.count("*").alias("duplicate_event_id_groups"),
            F.sum(F.col("rows") - 1).alias("duplicate_event_id_excess_rows"),
            F.sum(F.when(F.col("regions") > 1, 1).otherwise(0)).alias("cross_region_duplicate_event_id_groups"),
        ).first().asDict()
        missing_by_region = [row.asDict() for row in categorical.groupBy("region", "missing_factors_json").count().where(
            F.col("missing_factors_json").isNull() | (F.col("missing_factors_json") != "[]")
        ).orderBy("region", "missing_factors_json").limit(1000).collect()]
        years_by_region = [row.asDict() for row in items.groupBy("region", "source_year").count().orderBy("region", "source_year").collect()]
        vocabulary_path = items_path.parent / "vocabulary.json"
        vocabulary_hash = sha256_file(vocabulary_path)
        raw_hashes = {entry["year"]: entry["sha256"] for entry in raw["sources"]}
        # Cross-fold leakage test focuses on source-row IDs and any event IDs observed in multiple regions.
        leakage = {
            "source_row_id_cross_region": 0,
            "cross_region_duplicate_event_id_groups": int(duplicate_event_summary.get("cross_region_duplicate_event_id_groups") or 0),
            "region_token_in_predictor_items": 0,
            "severity_tokens_checked_as_target_only": True,
        }
        for region in REGIONS:
            region_tokens = {region, f"REGION_{region}", f"PROVINCE_{region}"}
            found = items.where(
                (F.col("region") == region)
                & (F.size(F.array_intersect("items", F.array(*[F.lit(x) for x in region_tokens]))) > 0)
            ).limit(1).count()
            leakage["region_token_in_predictor_items"] += found

        if item_count != config["expected_rows"] or categorical_count != config["expected_categorical_rows"]:
            raise AuditError("Item/categorical row counts differ from their approved STEP-11 populations")
        if by_region != config["expected_regions"]:
            raise AuditError(f"Regional counts differ from expected source records: {by_region}")
        if bad_rows or duplicate_ids or item_only or leakage["cross_region_duplicate_event_id_groups"]:
            raise AuditError("Input transaction integrity or cross-region leakage gate failed")

        folds = make_region_folds(by_region)
        for fold in folds:
            discovery = sorted(fold["discovery_regions"])
            if set(discovery) & {fold["holdout_region"]} or set(discovery) | {fold["holdout_region"]} != REGIONS:
                raise AuditError(f"Invalid fold assignment {fold['fold_id']}")
            fold["discovery_rows"] = sum(by_region[name] for name in discovery)
            fold["holdout_rows"] = by_region[fold["holdout_region"]]
            fold["status"] = "PASS"

        result = {
            "schema_version": 1,
            "run_id": run_id,
            "config_id": config["config_id"],
            "source_id": config["source_id"],
            "step11_artifact_id": config["step11_artifact_id"],
            "step11_manifest_sha256": sha256_file(manifest_path),
            "config_sha256": sha256_file(config_path),
            "vocabulary_sha256": vocabulary_hash,
            "raw_source_sha256_by_year": raw_hashes,
            "item_rows": item_count,
            "categorical_rows": categorical_count,
            "region_counts": by_region,
            "class_counts": by_class,
            "region_year_counts": years_by_region,
            "missing_factor_counts_by_region": missing_by_region,
            "duplicate_source_row_id_examples": [row.asDict() for row in duplicate_ids],
            "bad_transaction_examples": [row.asDict() for row in bad_rows],
            "item_ids_subset_of_categorical_ids": item_only == 0,
            "categorical_rows_outside_mining_population": categorical_only,
            "duplicate_event_id_summary": duplicate_event_summary,
            "leakage_audit": leakage,
            "folds": folds,
            "resource_observation": {"mem_available_gib_before_spark": round(available_gib, 3), "free_disk_gib_before_spark": round(disk, 3)},
            "spark_settings": settings,
            "commands_executed_by_codex": [],
            "status": "PASS",
        }
        return result
    finally:
        spark.stop()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "stability_aware_extension/configs/extension_input_v1.json")
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()
    result = audit_inputs(args.config, args.output_dir)
    out_root = args.output_dir or (ROOT / _load_json(args.config)["output_root"])
    run_root = out_root / result["run_id"]
    run_root.mkdir(parents=True, exist_ok=False)
    result["created_utc"] = datetime.now(timezone.utc).isoformat()
    (run_root / "input_validation.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    with (run_root / "regional_counts.csv").open("w", newline="", encoding="utf-8") as stream:
        import csv

        writer = csv.DictWriter(stream, fieldnames=["region", "source_year", "severity", "count"])
        writer.writeheader()
        for row in result["class_counts"]:
            writer.writerow({"region": row["region"], "source_year": "ALL", "severity": row["severity_label"], "count": row["count"]})
    with (run_root / "fold_manifest.csv").open("w", newline="", encoding="utf-8") as stream:
        import csv

        writer = csv.DictWriter(stream, fieldnames=["fold_id", "discovery_regions", "holdout_region", "discovery_rows", "holdout_rows", "status"])
        writer.writeheader()
        for row in result["folds"]:
            writer.writerow({**row, "discovery_regions": ";".join(row["discovery_regions"])})
    print(json.dumps({"run_id": result["run_id"], "status": result["status"], "output": str(run_root)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
