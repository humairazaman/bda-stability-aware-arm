"""Discovery-only Spark FP-Growth and severity CAR candidate generation.

This module reuses the verified STEP-11 unresampled item arrays and the S33-S34
fold manifest. It does not score stability or read a held-out region into the
FP-Growth estimator.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import shutil
import sys
import time
import traceback
from datetime import datetime, timezone
from decimal import Decimal, ROUND_CEILING
from pathlib import Path
from typing import Any, Iterable


ROOT = Path(__file__).resolve().parents[3]
SEVERITY_LABELS = ("FATAL", "MAJOR", "MINOR")
SEVERITY_ITEMS = tuple(f"SEVERITY_{label}" for label in SEVERITY_LABELS)
FOLD_COLUMNS = ("fold_id", "discovery_regions", "holdout_region", "discovery_rows", "holdout_rows", "status")
MODEL_ITEMSET_COLUMNS = {"items", "freq"}
MODEL_RULE_COLUMNS = {"antecedent", "consequent", "confidence", "lift"}
ITEMSET_OUTPUT_COLUMNS = {
    "run_id", "fold_id", "source_id", "step11_artifact_id", "discovery_regions", "holdout_region",
    "items", "freq", "support", "min_support", "n_discovery",
}
CANDIDATE_OUTPUT_COLUMNS = {
    "run_id", "fold_id", "source_id", "step11_artifact_id", "discovery_regions", "holdout_region",
    "rule_id", "antecedent", "consequent", "severity_label", "joint_count",
    "antecedent_count", "consequent_count", "support", "confidence", "lift",
    "spark_confidence", "spark_lift", "min_support", "n_discovery",
}


class MiningError(RuntimeError):
    """Raised when an input, fold, resource, or mining contract is violated."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def canonical_rule_id(antecedent: Iterable[str], consequent: Iterable[str]) -> str:
    """Return a deterministic ID for a sorted antecedent and consequent."""
    record = {
        "antecedent": sorted(antecedent),
        "consequent": sorted(consequent),
    }
    payload = json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def minimum_count(min_support: float, transaction_count: int) -> int:
    """Compute the inclusive integer support boundary without float rounding."""
    if not math.isfinite(min_support) or not 0.0 < min_support <= 1.0:
        raise MiningError("min_support must be finite and in (0, 1]")
    if transaction_count <= 0:
        raise MiningError("transaction_count must be positive")
    product = Decimal(str(min_support)) * transaction_count
    return int(product.to_integral_value(rounding=ROUND_CEILING))


def validate_fold(fold: dict[str, Any], expected_regions: Iterable[str]) -> dict[str, Any]:
    """Check a fold is a two-region discovery / one-region holdout partition."""
    regions = set(expected_regions)
    discovery = tuple(sorted(set(fold.get("discovery_regions", ()))))
    holdout = fold.get("holdout_region")
    if len(regions) != 3 or len(discovery) != 2:
        raise MiningError("Each fold must use two discovery regions from exactly three regions")
    if holdout not in regions or holdout in discovery or set(discovery) | {holdout} != regions:
        raise MiningError("Discovery and holdout regions must form a disjoint complete partition")
    if int(fold.get("discovery_rows", 0)) <= 0 or int(fold.get("holdout_rows", 0)) <= 0:
        raise MiningError("Fold discovery and holdout populations must be positive")
    return {**fold, "discovery_regions": list(discovery)}


def validate_model_columns(itemset_columns: Iterable[str], rule_columns: Iterable[str]) -> None:
    """Fail clearly if the installed Spark FP-Growth output contract differs."""
    itemset_missing = MODEL_ITEMSET_COLUMNS - set(itemset_columns)
    rule_missing = MODEL_RULE_COLUMNS - set(rule_columns)
    if itemset_missing or rule_missing:
        raise MiningError(
            f"Unexpected Spark FP-Growth schema: itemset missing={sorted(itemset_missing)}, "
            f"association-rule missing={sorted(rule_missing)}"
        )


def validate_candidate_record(record: dict[str, Any], holdout_region: str) -> None:
    """Validate candidate scope and the single-severity-consequent contract."""
    if holdout_region in record.get("discovery_regions", []):
        raise MiningError("Held-out region leaked into candidate discovery metadata")
    antecedent = record.get("antecedent", [])
    consequent = record.get("consequent", [])
    if not 1 <= len(antecedent) <= 3 or len(antecedent) != len(set(antecedent)):
        raise MiningError("Candidate antecedent must contain 1–3 unique predictor tokens")
    if any(token.startswith("SEVERITY_") for token in antecedent):
        raise MiningError("Severity token cannot appear in candidate antecedent")
    if len(consequent) != 1 or consequent[0] not in SEVERITY_ITEMS:
        raise MiningError("Candidate consequent must be exactly one known severity token")
    for name in ("support", "confidence", "lift"):
        value = record.get(name)
        if value is None or not math.isfinite(float(value)) or float(value) < 0:
            raise MiningError(f"Candidate metric {name} must be finite and nonnegative")
    if float(record["support"]) > 1 or float(record["confidence"]) > 1:
        raise MiningError("Support and confidence must not exceed one")


def _load_json(path: Path) -> dict[str, Any]:
    try:
        with path.open(encoding="utf-8") as stream:
            return json.load(stream)
    except (OSError, json.JSONDecodeError) as exc:
        raise MiningError(f"Cannot load JSON input {path}: {exc}") from exc


def _load_fold_manifest(path: Path, audit: dict[str, Any], expected_regions: list[str]) -> list[dict[str, Any]]:
    if audit.get("status") != "PASS":
        raise MiningError("The recorded S33-S34 input audit is not PASS")
    folds_by_id = {fold["fold_id"]: fold for fold in audit.get("folds", [])}
    if len(folds_by_id) != 3:
        raise MiningError("The input audit must contain exactly three verified folds")
    parsed: list[dict[str, Any]] = []
    try:
        with path.open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                if row.get("status") != "PASS":
                    raise MiningError(f"Fold manifest row is not PASS: {row.get('fold_id')}")
                manifest_fold = {
                    "fold_id": row["fold_id"],
                    "discovery_regions": sorted(filter(None, row["discovery_regions"].split(";"))),
                    "holdout_region": row["holdout_region"],
                    "discovery_rows": int(row["discovery_rows"]),
                    "holdout_rows": int(row["holdout_rows"]),
                    "status": row["status"],
                }
                verified = validate_fold(manifest_fold, expected_regions)
                prior = folds_by_id.get(verified["fold_id"])
                if not prior or sorted(prior["discovery_regions"]) != verified["discovery_regions"]:
                    raise MiningError(f"Fold differs from the PASS input-audit JSON: {verified['fold_id']}")
                if prior["holdout_region"] != verified["holdout_region"]:
                    raise MiningError(f"Holdout differs from the PASS input-audit JSON: {verified['fold_id']}")
                if int(prior["discovery_rows"]) != verified["discovery_rows"] or int(prior["holdout_rows"]) != verified["holdout_rows"]:
                    raise MiningError(f"Fold population differs from the PASS input-audit JSON: {verified['fold_id']}")
                parsed.append(verified)
    except OSError as exc:
        raise MiningError(f"Cannot read fold manifest {path}: {exc}") from exc
    if len(parsed) != 3 or len({fold["fold_id"] for fold in parsed}) != 3:
        raise MiningError("Fold CSV must contain three unique verified folds")
    return sorted(parsed, key=lambda item: item["fold_id"])


def _verify_upstream(config: dict[str, Any], config_path: Path) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    audit = _load_json(ROOT / config["input_audit_json"])
    if audit.get("run_id") != config["input_audit_run_id"]:
        raise MiningError("Configured input-audit run ID does not match its JSON")
    if audit.get("source_id") != config["source_id"] or audit.get("step11_artifact_id") != config["step11_artifact_id"]:
        raise MiningError("Input-audit provenance differs from the approved mining config")
    if audit.get("config_sha256") != sha256_file(ROOT / config["input_audit_config"]):
        raise MiningError("Input-audit configuration changed since the verified audit")

    manifest_path = ROOT / config["step11_manifest"]
    step11 = _load_json(manifest_path)
    if step11.get("source_id") != config["source_id"] or step11.get("artifact_id") != config["step11_artifact_id"]:
        raise MiningError("STEP-11 manifest identity does not match the approved mining config")
    if audit.get("step11_manifest_sha256") != sha256_file(manifest_path):
        raise MiningError("STEP-11 manifest fingerprint differs from the verified audit")

    # Reuse the existing source-manifest validator and fingerprint verifier.
    source_module_root = str(ROOT / "src")
    if source_module_root not in sys.path:
        sys.path.insert(0, source_module_root)
    try:
        from bda_arm.shared.artifacts import load_manifest, verify_manifest_sources

        raw_manifest = load_manifest(ROOT / "artifacts/manifests/raw_sources.json")
        if raw_manifest.get("source_id") != config["source_id"]:
            raise MiningError("Raw source manifest ID differs from the approved source ID")
        verify_manifest_sources(raw_manifest)
    except (ImportError, OSError, ValueError) as exc:
        raise MiningError(f"Cannot verify raw source manifest using shared utility: {exc}") from exc

    item_root = ROOT / config["items_path"]
    item_entries = [entry for entry in step11["data_files"]["transactions"] if entry["path"].startswith("items/")]
    if not item_entries:
        raise MiningError("STEP-11 manifest contains no item-array files")
    for entry in item_entries:
        artifact_file = item_root.parent / entry["path"]
        if not artifact_file.is_file() or artifact_file.stat().st_size != entry["size_bytes"]:
            raise MiningError(f"STEP-11 item-array file missing or changed size: {entry['path']}")
        if sha256_file(artifact_file) != entry["sha256"]:
            raise MiningError(f"STEP-11 item-array fingerprint changed: {entry['path']}")
    folds = _load_fold_manifest(ROOT / config["fold_manifest_csv"], audit, config["expected_regions"])
    return audit, step11, folds


def _resource_observation(settings: dict[str, Any]) -> dict[str, float]:
    memory_text = Path("/proc/meminfo").read_text(encoding="ascii")
    available_kib = int(next(line.split()[1] for line in memory_text.splitlines() if line.startswith("MemAvailable:")))
    available_gib = available_kib / (1024**2)
    free_disk_gib = shutil.disk_usage(ROOT).free / (1024**3)
    if available_gib < settings["min_available_memory_gib"] or free_disk_gib < settings["min_free_disk_gib"]:
        raise MiningError(
            f"Resource gate failed: MemAvailable={available_gib:.3f} GiB, free_disk={free_disk_gib:.3f} GiB"
        )
    return {"mem_available_gib_before_spark": round(available_gib, 3), "free_disk_gib_before_spark": round(free_disk_gib, 3)}


def _spark_session(settings: dict[str, Any], event_log_dir: Path):
    from pyspark.sql import SparkSession

    return (
        SparkSession.builder.appName("BDA-EXT-STEP-04-discovery-fpgrowth")
        .master(settings["master"])
        .config("spark.driver.memory", settings["driver_memory"])
        .config("spark.sql.shuffle.partitions", str(settings["shuffle_partitions"]))
        .config("spark.default.parallelism", str(settings["fpgrowth_partitions"]))
        .config("spark.ui.enabled", "false")
        .config("spark.sql.warehouse.dir", "/tmp/bda-extension-spark-warehouse")
        .config("spark.eventLog.enabled", str(settings["event_log"]).lower())
        .config("spark.eventLog.dir", event_log_dir.resolve().as_uri())
        .getOrCreate()
    )


def _metric_summary(frame) -> dict[str, Any]:
    from pyspark.sql import functions as F

    result = frame.agg(
        F.count("rule_id").alias("rule_count"),
        F.min("support").alias("support_min"), F.avg("support").alias("support_mean"),
        F.expr("percentile_approx(support, 0.5, 10000)").alias("support_median"), F.max("support").alias("support_max"),
        F.min("confidence").alias("confidence_min"), F.avg("confidence").alias("confidence_mean"),
        F.expr("percentile_approx(confidence, 0.5, 10000)").alias("confidence_median"), F.max("confidence").alias("confidence_max"),
        F.min("lift").alias("lift_min"), F.avg("lift").alias("lift_mean"),
        F.expr("percentile_approx(lift, 0.5, 10000)").alias("lift_median"), F.max("lift").alias("lift_max"),
    ).first().asDict()
    return result


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else value for key, value in row.items()})


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _file_inventory(root: Path) -> list[dict[str, Any]]:
    files = []
    for path in sorted(item for item in root.rglob("*") if item.is_file() and item.name != "run_manifest.json"):
        files.append({"path": path.relative_to(root).as_posix(), "size_bytes": path.stat().st_size, "sha256": sha256_file(path)})
    return files


def run_fp_growth(
    config_path: Path,
    min_support: float,
    fold_ids: list[str],
    *,
    execution_scope: str,
) -> dict[str, Any]:
    """Mine one or all verified folds sequentially and emit versioned artifacts."""
    config = _load_json(config_path)
    audit, step11, verified_folds = _verify_upstream(config, config_path)
    folds_by_id = {fold["fold_id"]: fold for fold in verified_folds}
    if not fold_ids or len(fold_ids) != len(set(fold_ids)) or not set(fold_ids) <= set(folds_by_id):
        raise MiningError(f"Requested fold IDs are invalid: {fold_ids}")
    minimum_count(min_support, 1)
    selected_folds = [folds_by_id[fold_id] for fold_id in sorted(fold_ids)]
    if execution_scope not in {"pilot", "all_folds"}:
        raise MiningError("execution_scope must be pilot or all_folds")
    resource = _resource_observation(config["spark"])
    code_hash = sha256_file(Path(__file__))
    config_hash = sha256_file(config_path)
    support_text = f"{min_support:.6f}".replace(".", "p")
    scope_token = "all-folds" if execution_scope == "all_folds" else selected_folds[0]["fold_id"]
    run_id = (
        f"spark-fpgrowth-{config['config_id']}-{config['source_id'][:12]}-"
        f"cfg-{config_hash[:10]}-code-{code_hash[:10]}-{scope_token}-s{support_text}"
    )
    output_root = ROOT / config["output_root"] / run_id
    if output_root.exists():
        raise MiningError(f"Refusing to overwrite existing run directory: {output_root}")
    output_root.mkdir(parents=True)
    event_log_dir = output_root / "spark-events"
    event_log_dir.mkdir()

    started = datetime.now(timezone.utc).isoformat()
    started_clock = time.monotonic()
    fold_summaries: list[dict[str, Any]] = []
    severity_summaries: list[dict[str, Any]] = []
    population_rows: list[dict[str, Any]] = []
    status = "FAILED"
    error_text = None
    spark = None
    try:
        spark = _spark_session(config["spark"], event_log_dir)
        spark.sparkContext.setLogLevel("WARN")
        from pyspark.ml.fpm import FPGrowth
        from pyspark.sql import functions as F

        items_path = ROOT / config["items_path"]
        source_frame = spark.read.parquet(str(items_path))
        required_source_columns = {"source_id", "source_row_id", "source_event_id", "source_year", "region", "severity_label", "items"}
        if required_source_columns - set(source_frame.columns):
            raise MiningError(f"STEP-11 item schema missing columns: {sorted(required_source_columns - set(source_frame.columns))}")
        if source_frame.schema["items"].dataType.simpleString() != "array<string>":
            raise MiningError(f"Expected items array<string>, got {source_frame.schema['items'].dataType.simpleString()}")

        for fold in selected_folds:
            fold_id = fold["fold_id"]
            discovery_regions = fold["discovery_regions"]
            fold_root = output_root / fold_id
            fold_root.mkdir()
            # Apply the fold filter before creating the estimator input. The holdout is never selected.
            discovery_context = source_frame.where(F.col("region").isin(discovery_regions))
            population_count = discovery_context.count()
            if population_count != fold["discovery_rows"]:
                raise MiningError(f"Discovery count mismatch for {fold_id}: {population_count}")
            observed_regions = sorted(row["region"] for row in discovery_context.select("region").distinct().collect())
            if observed_regions != discovery_regions:
                raise MiningError(f"Discovery regions mismatch for {fold_id}: {observed_regions}")
            by_region_severity = [row.asDict() for row in (
                discovery_context.groupBy("region", "source_year", "severity_label")
                .count().orderBy("region", "source_year", "severity_label").collect()
            )]
            for row in by_region_severity:
                population_rows.append({"run_id": run_id, "fold_id": fold_id, **row})

            threshold_count = minimum_count(min_support, population_count)
            transaction_input = discovery_context.select("items")
            estimator = FPGrowth(
                itemsCol="items",
                minSupport=min_support,
                minConfidence=float(config["min_confidence_for_rule_generation"]),
                numPartitions=int(config["spark"]["fpgrowth_partitions"]),
            )
            model = estimator.fit(transaction_input)
            raw_itemsets = model.freqItemsets
            raw_rules = model.associationRules
            validate_model_columns(raw_itemsets.columns, raw_rules.columns)

            itemsets = raw_itemsets.select(F.array_sort("items").alias("items"), F.col("freq").cast("long").alias("freq"))
            below_boundary = itemsets.where(F.col("freq") < F.lit(threshold_count)).limit(1).count()
            if below_boundary:
                raise MiningError(f"Spark returned an itemset below inclusive support count {threshold_count} in {fold_id}")
            itemset_count = itemsets.count()
            itemset_length_rows = [row.asDict() for row in (
                itemsets.select(F.size("items").alias("itemset_length"), "freq")
                .groupBy("itemset_length").count().orderBy("itemset_length").collect()
            )]

            normalized_rules = (
                raw_rules
                .select(
                    F.array_sort("antecedent").alias("antecedent"),
                    F.array_sort("consequent").alias("consequent"),
                    F.col("confidence").cast("double").alias("spark_confidence"),
                    F.col("lift").cast("double").alias("spark_lift"),
                )
                .where(
                    (F.size("consequent") == 1)
                    & (F.size("antecedent") >= 1)
                    & (F.size("antecedent") <= int(config["max_antecedent_predictors"]))
                    & F.element_at("consequent", 1).isin(list(SEVERITY_ITEMS))
                    & (F.size(F.filter("antecedent", lambda token: token.startswith("SEVERITY_"))) == 0)
                )
                .withColumn("union_items", F.array_sort(F.concat("antecedent", "consequent")))
                .where(F.size(F.filter("union_items", lambda token: token.startswith("SEVERITY_"))) == 1)
                .withColumn("severity_token", F.element_at("consequent", 1))
            )
            full_counts = itemsets.select(F.col("items").alias("union_items"), F.col("freq").alias("joint_count"))
            antecedent_counts = itemsets.select(F.col("items").alias("antecedent"), F.col("freq").alias("antecedent_count"))
            severity_counts = (
                itemsets.where(F.size("items") == 1)
                .select(F.element_at("items", 1).alias("severity_token"), F.col("freq").alias("consequent_count"))
            )
            candidates = (
                normalized_rules
                .join(full_counts, on="union_items", how="inner")
                .join(antecedent_counts, on="antecedent", how="inner")
                .join(severity_counts, on="severity_token", how="inner")
                .withColumn("support", F.col("joint_count") / F.lit(population_count))
                .withColumn("confidence", F.col("joint_count") / F.col("antecedent_count"))
                .withColumn(
                    "lift",
                    (F.col("joint_count") * F.lit(population_count)) /
                    (F.col("antecedent_count") * F.col("consequent_count")),
                )
                .withColumn("severity_label", F.regexp_replace("severity_token", "^SEVERITY_", ""))
                .withColumn(
                    "rule_json",
                    F.to_json(F.struct(F.col("antecedent").alias("antecedent"), F.col("consequent").alias("consequent"))),
                )
                .withColumn("rule_id", F.sha2("rule_json", 256))
                .drop("rule_json", "union_items", "severity_token")
                .dropDuplicates(["rule_id"])
                .withColumn("run_id", F.lit(run_id))
                .withColumn("fold_id", F.lit(fold_id))
                .withColumn("source_id", F.lit(config["source_id"]))
                .withColumn("step11_artifact_id", F.lit(config["step11_artifact_id"]))
                .withColumn("discovery_regions", F.array(*[F.lit(region) for region in discovery_regions]))
                .withColumn("holdout_region", F.lit(fold["holdout_region"]))
                .withColumn("min_support", F.lit(float(min_support)))
                .withColumn("n_discovery", F.lit(population_count).cast("long"))
            )
            validate_output_columns(candidates.columns, CANDIDATE_OUTPUT_COLUMNS, "candidate")

            # Spark's rule metrics must agree with the exact integer-count oracle.
            metric_mismatches = candidates.where(
                (F.abs(F.col("confidence") - F.col("spark_confidence")) > F.lit(1e-9))
                | (F.abs(F.col("lift") - F.col("spark_lift")) > F.lit(1e-9))
            ).limit(1).count()
            if metric_mismatches:
                raise MiningError(f"Exact count metrics disagree with Spark associationRules in {fold_id}")

            rule_count = candidates.count()
            severity_rows = []
            for label in SEVERITY_LABELS:
                subset = candidates.where(F.col("severity_label") == label)
                summary = _metric_summary(subset)
                summary["candidate_rule_count"] = summary.pop("rule_count")
                severity_rows.append({"run_id": run_id, "fold_id": fold_id, "severity_label": label, **summary})
            candidate_metrics = _metric_summary(candidates)
            candidate_metrics["candidate_rule_count"] = candidate_metrics.pop("rule_count")
            fold_summary = {
                "run_id": run_id,
                "fold_id": fold_id,
                "discovery_regions": discovery_regions,
                "holdout_region": fold["holdout_region"],
                "discovery_rows": population_count,
                "holdout_rows": fold["holdout_rows"],
                "min_support": min_support,
                "minimum_support_count": threshold_count,
                "frequent_itemset_count": itemset_count,
                "candidate_rule_count": rule_count,
                "status": "PASS",
                **{key: value for key, value in candidate_metrics.items() if key != "candidate_rule_count"},
            }
            fold_summaries.append(fold_summary)
            severity_summaries.extend(severity_rows)

            itemset_output = (
                itemsets
                .withColumn("run_id", F.lit(run_id))
                .withColumn("fold_id", F.lit(fold_id))
                .withColumn("source_id", F.lit(config["source_id"]))
                .withColumn("step11_artifact_id", F.lit(config["step11_artifact_id"]))
                .withColumn("discovery_regions", F.array(*[F.lit(region) for region in discovery_regions]))
                .withColumn("holdout_region", F.lit(fold["holdout_region"]))
                .withColumn("support", F.col("freq") / F.lit(population_count))
                .withColumn("min_support", F.lit(float(min_support)))
                .withColumn("n_discovery", F.lit(population_count).cast("long"))
            )
            validate_output_columns(itemset_output.columns, ITEMSET_OUTPUT_COLUMNS, "itemset")
            itemset_output.write.mode("errorifexists").parquet(str(fold_root / "itemsets"))
            candidates.select(*sorted(CANDIDATE_OUTPUT_COLUMNS)).write.mode("errorifexists").parquet(str(fold_root / "severity_rule_candidates"))
            _write_csv(fold_root / "itemset_length_counts.csv", itemset_length_rows, ["itemset_length", "count"])
            _write_json(fold_root / "fold_summary.json", fold_summary)
            _write_csv(fold_root / "severity_summary.csv", severity_rows, [
                "run_id", "fold_id", "severity_label", "candidate_rule_count",
                "support_min", "support_mean", "support_median", "support_max",
                "confidence_min", "confidence_mean", "confidence_median", "confidence_max",
                "lift_min", "lift_mean", "lift_median", "lift_max",
            ])
            try:
                plan_text = itemsets._jdf.queryExecution().executedPlan().toString()
                (fold_root / "physical_plan.txt").write_text(plan_text + "\n", encoding="utf-8")
            except Exception as exc:  # plan retrieval is diagnostic, never alters mining results
                (fold_root / "physical_plan_unavailable.txt").write_text(f"{type(exc).__name__}: {exc}\n", encoding="utf-8")
        status = "PASS"
    except Exception as exc:
        error_text = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        if spark is not None:
            spark.stop()
        completed = datetime.now(timezone.utc).isoformat()
        elapsed_seconds = round(time.monotonic() - started_clock, 3)
        if output_root.exists():
            summary_columns = [
                "run_id", "fold_id", "discovery_regions", "holdout_region", "discovery_rows", "holdout_rows",
                "min_support", "minimum_support_count", "frequent_itemset_count", "candidate_rule_count",
                "support_min", "support_mean", "support_median", "support_max",
                "confidence_min", "confidence_mean", "confidence_median", "confidence_max",
                "lift_min", "lift_mean", "lift_median", "lift_max", "status",
            ]
            _write_csv(output_root / "fold_summary.csv", fold_summaries, summary_columns)
            severity_fields = [
                "run_id", "fold_id", "severity_label", "candidate_rule_count",
                "support_min", "support_mean", "support_median", "support_max",
                "confidence_min", "confidence_mean", "confidence_median", "confidence_max",
                "lift_min", "lift_mean", "lift_median", "lift_max",
            ]
            _write_csv(output_root / "severity_summary.csv", severity_summaries, severity_fields)
            _write_csv(output_root / "discovery_population.csv", population_rows, ["run_id", "fold_id", "region", "source_year", "severity_label", "count"])
            manifest = {
                "schema_version": 1,
                "run_id": run_id,
                "config_id": config["config_id"],
                "config_sha256": config_hash,
                "code_sha256": code_hash,
                "source_id": config["source_id"],
                "step11_artifact_id": config["step11_artifact_id"],
                "step11_manifest_sha256": sha256_file(ROOT / config["step11_manifest"]),
                "raw_source_sha256_by_year": audit["raw_source_sha256_by_year"],
                "input_audit_run_id": audit["run_id"],
                "input_audit_status": audit["status"],
                "input_audit_sha256": sha256_file(ROOT / config["input_audit_json"]),
                "input_item_file_sha256": {entry["path"]: entry["sha256"] for entry in step11["data_files"]["transactions"] if entry["path"].startswith("items/")},
                "execution_scope": execution_scope,
                "min_support": min_support,
                "min_confidence_for_rule_generation": config["min_confidence_for_rule_generation"],
                "antecedent_predictor_limit": config["max_antecedent_predictors"],
                "candidate_policy": "single known severity consequent; no severity antecedent; 1-3 predictor antecedent items",
                "holdout_policy": "filter to discovery regions before estimator input; held-out province is never mined",
                "source_row_identity_policy": "source_row_id remains in the fingerprinted upstream artifact; aggregate outputs carry source/artifact IDs and input fingerprints",
                "stability_scoring_performed": False,
                "folds_requested": [fold["fold_id"] for fold in selected_folds],
                "folds_completed": [row["fold_id"] for row in fold_summaries],
                "fold_summaries": fold_summaries,
                "resource_observation": resource,
                "spark_settings": config["spark"],
                "elapsed_seconds": elapsed_seconds,
                "started_utc": started,
                "completed_utc": completed,
                "status": status,
                "error": error_text,
                "outputs": _file_inventory(output_root),
            }
            _write_json(output_root / "run_manifest.json", manifest)

    return {"run_id": run_id, "status": status, "output_dir": str(output_root), "fold_summaries": fold_summaries}


def validate_output_columns(actual: Iterable[str], required: set[str], label: str) -> None:
    missing = required - set(actual)
    if missing:
        raise MiningError(f"{label} output schema missing columns: {sorted(missing)}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "stability_aware_extension/configs/fp_growth_v1.json")
    parser.add_argument("--fold-id", help="Run one fold; defaults to the configured smallest-fold pilot")
    parser.add_argument("--all-folds", action="store_true", help="Run all verified folds sequentially")
    parser.add_argument("--min-support", type=float, help="Discovery-only FP-Growth minimum support")
    args = parser.parse_args(argv)
    try:
        config = _load_json(args.config)
        if args.all_folds and args.fold_id:
            raise MiningError("Choose either --all-folds or --fold-id")
        if args.all_folds:
            fold_ids = ["holdout_bangkok", "holdout_chonburi", "holdout_nakhon_ratchasima"]
            scope = "all_folds"
            min_support = args.min_support if args.min_support is not None else float(config["main_min_support"])
        else:
            fold_ids = [args.fold_id or config["pilot_fold_id"]]
            scope = "pilot"
            min_support = args.min_support if args.min_support is not None else float(config["pilot_min_support"])
        result = run_fp_growth(args.config, min_support, fold_ids, execution_scope=scope)
    except (MiningError, OSError, ValueError, KeyError) as exc:
        print(f"STATUS=FAIL\nERROR={type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(f"STATUS={result['status']}")
    print(f"RUN_ID={result['run_id']}")
    print(f"OUTPUT_DIR={result['output_dir']}")
    for fold in result["fold_summaries"]:
        print(
            f"{fold['fold_id']}: rows={fold['discovery_rows']}, "
            f"itemsets={fold['frequent_itemset_count']}, "
            f"severity_rule_candidates={fold['candidate_rule_count']}"
        )
    print("STABILITY_SCORING=NOT_RUN")
    return 0 if result["status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
