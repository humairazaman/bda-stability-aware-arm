"""Compute exact discovery-region metrics for FP-Growth severity candidates.

This S37 module reuses STEP-11 unresampled transactions and the verified S35
candidate artifacts. It never evaluates candidates on the held-out province.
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
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from stability_aware_extension.spark_mining import (
    ROOT,
    MiningError,
    _load_json,
    _verify_upstream,
    sha256_file,
)


METRIC_COLUMNS = (
    "run_id", "mining_run_id", "fold_id", "source_id", "step11_artifact_id",
    "rule_id", "antecedent", "consequent", "severity_label", "region",
    "n_region", "antecedent_count", "consequent_count", "joint_count",
    "antecedent_coverage", "support", "confidence", "lift",
)


class RegionalMetricsError(RuntimeError):
    """Raised when candidate provenance, metric counts, or resource gates fail."""


def metric_values(n_region: int, antecedent_count: int, consequent_count: int, joint_count: int) -> dict[str, float | None]:
    """Validate integer contingency counts and return exact-ratio metrics."""
    if n_region <= 0:
        raise RegionalMetricsError("Regional transaction count must be positive")
    if min(antecedent_count, consequent_count, joint_count) < 0:
        raise RegionalMetricsError("Contingency counts cannot be negative")
    if antecedent_count > n_region or consequent_count > n_region or joint_count > n_region:
        raise RegionalMetricsError("Contingency count exceeds regional population")
    lower = max(0, antecedent_count + consequent_count - n_region)
    upper = min(antecedent_count, consequent_count)
    if not lower <= joint_count <= upper:
        raise RegionalMetricsError("Joint count violates contingency-table bounds")

    support = joint_count / n_region
    coverage = antecedent_count / n_region
    confidence = joint_count / antecedent_count if antecedent_count else None
    lift = (
        (joint_count * n_region) / (antecedent_count * consequent_count)
        if antecedent_count and consequent_count
        else None
    )
    return {
        "antecedent_coverage": coverage,
        "support": support,
        "confidence": confidence,
        "lift": lift,
    }


def candidate_batch_size(configured_size: int, max_pairs: int, region_rows: int) -> int:
    """Bound each cross-join batch by the configured candidate×row pair cap."""
    if configured_size <= 0 or max_pairs <= 0 or region_rows <= 0:
        raise RegionalMetricsError("Batch size, pair limit, and regional row count must be positive")
    if region_rows > max_pairs:
        raise RegionalMetricsError("one candidate would exceed the configured candidate×transaction pair cap")
    return max(1, min(configured_size, max_pairs // region_rows))


def _resource_observation(settings: dict[str, Any]) -> dict[str, float]:
    text = Path("/proc/meminfo").read_text(encoding="ascii")
    available_kib = int(next(line.split()[1] for line in text.splitlines() if line.startswith("MemAvailable:")))
    available_gib = available_kib / (1024**2)
    free_disk_gib = shutil.disk_usage(ROOT).free / (1024**3)
    if available_gib < settings["min_available_memory_gib"] or free_disk_gib < settings["min_free_disk_gib"]:
        raise RegionalMetricsError(
            f"Resource gate failed: MemAvailable={available_gib:.3f} GiB, free_disk={free_disk_gib:.3f} GiB"
        )
    return {"mem_available_gib_before_spark": round(available_gib, 3), "free_disk_gib_before_spark": round(free_disk_gib, 3)}


def _write_csv(path: Path, rows: list[dict[str, Any]], fields: tuple[str, ...] | list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(fields), extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: ("null" if value is None else value) for key, value in row.items()})


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _candidate_fingerprint_check(mining_root: Path, manifest: dict[str, Any], fold_ids: set[str]) -> None:
    if manifest.get("status") != "PASS" or manifest.get("stability_scoring_performed") is not False:
        raise RegionalMetricsError("FP-Growth run must be PASS and must not include stability scoring")
    if not fold_ids.issubset(set(manifest.get("folds_completed", []))):
        raise RegionalMetricsError("FP-Growth manifest does not contain all required fold outputs")
    required = {
        entry["path"]: entry
        for entry in manifest.get("outputs", [])
        if any(entry["path"].startswith(f"{fold_id}/severity_rule_candidates/") for fold_id in fold_ids)
    }
    if not required:
        raise RegionalMetricsError("FP-Growth manifest has no fingerprinted candidate artifacts")
    for relative, entry in required.items():
        path = mining_root / relative
        if not path.is_file() or path.stat().st_size != entry["size_bytes"] or sha256_file(path) != entry["sha256"]:
            raise RegionalMetricsError(f"Candidate artifact missing or changed: {relative}")


def run_regional_metrics(config_path: Path) -> dict[str, Any]:
    """Create per-candidate exact metrics in both discovery provinces per fold."""
    config = _load_json(config_path)
    fp_config_path = ROOT / config["fp_growth_config"]
    fp_config = _load_json(fp_config_path)
    audit, step11, folds = _verify_upstream(fp_config, fp_config_path)
    mining_root = ROOT / fp_config["output_root"] / config["mining_run_id"]
    mining_manifest_path = mining_root / "run_manifest.json"
    mining_manifest = _load_json(mining_manifest_path)
    if mining_manifest.get("run_id") != config["mining_run_id"]:
        raise RegionalMetricsError("Configured FP-Growth run ID differs from its manifest")
    if mining_manifest.get("source_id") != fp_config["source_id"] or mining_manifest.get("step11_artifact_id") != fp_config["step11_artifact_id"]:
        raise RegionalMetricsError("FP-Growth run provenance differs from the approved source or STEP-11 artifact")
    folds_by_id = {fold["fold_id"]: fold for fold in folds}
    _candidate_fingerprint_check(mining_root, mining_manifest, set(folds_by_id))

    resource = _resource_observation(config["spark"])
    code_hash = sha256_file(Path(__file__))
    config_hash = sha256_file(config_path)
    run_id = f"regional-metrics-{config['config_id']}-{fp_config['source_id'][:12]}-cfg-{config_hash[:10]}-code-{code_hash[:10]}"
    output_root = ROOT / config["output_root"] / run_id
    if output_root.exists():
        raise RegionalMetricsError(f"Refusing to overwrite existing run directory: {output_root}")
    output_root.mkdir(parents=True)
    event_log_dir = output_root / "spark-events"
    event_log_dir.mkdir()
    started = datetime.now(timezone.utc).isoformat()
    started_clock = time.monotonic()
    spark = None
    status = "FAILED"
    error = None
    fold_summaries: list[dict[str, Any]] = []
    all_metrics: list[dict[str, Any]] = []
    try:
        from pyspark.sql import SparkSession
        from pyspark.sql import functions as F
        from pyspark.sql.types import ArrayType, StringType, StructField, StructType

        settings = config["spark"]
        spark = (
            SparkSession.builder.appName("BDA-EXT-S37-regional-metrics")
            .master(settings["master"])
            .config("spark.driver.memory", settings["driver_memory"])
            .config("spark.sql.shuffle.partitions", str(settings["shuffle_partitions"]))
            .config("spark.ui.enabled", "false")
            .config("spark.sql.warehouse.dir", "/tmp/bda-extension-spark-warehouse")
            .config("spark.eventLog.enabled", str(settings["event_log"]).lower())
            .config("spark.eventLog.dir", event_log_dir.resolve().as_uri())
            .getOrCreate()
        )
        spark.sparkContext.setLogLevel("WARN")
        source = spark.read.parquet(str(ROOT / fp_config["items_path"]))
        required = {"source_id", "source_row_id", "region", "severity_label", "items"}
        if required - set(source.columns):
            raise RegionalMetricsError(f"STEP-11 item schema missing columns: {sorted(required - set(source.columns))}")
        if source.schema["items"].dataType.simpleString() != "array<string>":
            raise RegionalMetricsError("STEP-11 items field must be array<string>")

        candidate_schema = StructType([
            StructField("rule_id", StringType(), False),
            StructField("antecedent", ArrayType(StringType(), False), False),
            StructField("consequent", ArrayType(StringType(), False), False),
        ])
        for fold_id in sorted(folds_by_id):
            fold = folds_by_id[fold_id]
            discovery = list(fold["discovery_regions"])
            holdout = fold["holdout_region"]
            # This is the first action on the transaction rows for the fold; holdout is excluded here.
            discovery_frame = source.where(F.col("region").isin(discovery)).select("source_row_id", "region", "items")
            observed_by_region = {row["region"]: row["count"] for row in discovery_frame.groupBy("region").count().collect()}
            if set(observed_by_region) != set(discovery):
                raise RegionalMetricsError(f"Discovery region coverage mismatch for {fold_id}: {observed_by_region}")

            candidate_path = mining_root / fold_id / "severity_rule_candidates"
            candidate_frame = spark.read.parquet(str(candidate_path))
            candidate_columns = {"rule_id", "antecedent", "consequent", "severity_label", "fold_id", "holdout_region", "discovery_regions"}
            if candidate_columns - set(candidate_frame.columns):
                raise RegionalMetricsError(f"Candidate schema missing columns: {sorted(candidate_columns - set(candidate_frame.columns))}")
            if candidate_frame.where(
                (F.col("fold_id") != fold_id)
                | (F.col("holdout_region") != holdout)
                | (F.col("discovery_regions") != F.array(*[F.lit(region) for region in discovery]))
            ).limit(1).count():
                raise RegionalMetricsError(f"Candidate fold metadata mismatch or held-out region leakage: {fold_id}")
            candidate_count = candidate_frame.count()
            if candidate_count > int(config["max_candidates_per_fold"]):
                raise RegionalMetricsError(f"Candidate count exceeds configured safety cap for {fold_id}: {candidate_count}")
            candidates = candidate_frame.select("rule_id", "antecedent", "consequent", "severity_label").orderBy("rule_id").collect()
            candidate_rows = [row.asDict(recursive=True) for row in candidates]
            if len({row["rule_id"] for row in candidate_rows}) != candidate_count:
                raise RegionalMetricsError(f"Candidate rule IDs are not unique for {fold_id}")

            regional_rows: list[dict[str, Any]] = []
            for region in discovery:
                region_frame = discovery_frame.where(F.col("region") == region).select("items")
                n_region = int(observed_by_region[region])
                batch_size = candidate_batch_size(
                    int(config["candidate_batch_size"]),
                    int(config["max_candidate_transaction_pairs"]),
                    n_region,
                )
                for offset in range(0, candidate_count, batch_size):
                    batch = candidate_rows[offset:offset + batch_size]
                    if not batch:
                        continue
                    batch_df = spark.createDataFrame(
                        [(r["rule_id"], r["antecedent"], r["consequent"]) for r in batch],
                        schema=candidate_schema,
                    )
                    joined = batch_df.crossJoin(region_frame)
                    antecedent_match = F.size(F.array_except(F.col("antecedent"), F.col("items"))) == 0
                    consequent_match = F.array_contains(F.col("items"), F.element_at(F.col("consequent"), 1))
                    counts = joined.groupBy("rule_id").agg(
                        F.sum(F.when(antecedent_match, 1).otherwise(0)).cast("long").alias("antecedent_count"),
                        F.sum(F.when(consequent_match, 1).otherwise(0)).cast("long").alias("consequent_count"),
                        F.sum(F.when(antecedent_match & consequent_match, 1).otherwise(0)).cast("long").alias("joint_count"),
                    ).collect()
                    count_by_id = {row["rule_id"]: row.asDict() for row in counts}
                    for candidate in batch:
                        c = count_by_id.get(candidate["rule_id"], {})
                        a = int(c.get("antecedent_count") or 0)
                        y = int(c.get("consequent_count") or 0)
                        j = int(c.get("joint_count") or 0)
                        metrics = metric_values(n_region, a, y, j)
                        regional_rows.append({
                            "run_id": run_id,
                            "mining_run_id": config["mining_run_id"],
                            "fold_id": fold_id,
                            "source_id": fp_config["source_id"],
                            "step11_artifact_id": fp_config["step11_artifact_id"],
                            "rule_id": candidate["rule_id"],
                            "antecedent": json.dumps(candidate["antecedent"], ensure_ascii=False, separators=(",", ":")),
                            "consequent": json.dumps(candidate["consequent"], ensure_ascii=False, separators=(",", ":")),
                            "severity_label": candidate["severity_label"],
                            "region": region,
                            "n_region": n_region,
                            "antecedent_count": a,
                            "consequent_count": y,
                            "joint_count": j,
                            **metrics,
                        })
            if len(regional_rows) != candidate_count * len(discovery):
                raise RegionalMetricsError(f"Incomplete candidate×discovery-region metrics for {fold_id}")
            all_metrics.extend(regional_rows)
            fold_summaries.append({
                "run_id": run_id,
                "mining_run_id": config["mining_run_id"],
                "fold_id": fold_id,
                "discovery_regions": ";".join(discovery),
                "holdout_region": holdout,
                "candidate_count": candidate_count,
                "discovery_region_metric_rows": len(regional_rows),
                "status": "PASS",
            })

        _write_csv(output_root / "regional_metrics.csv", all_metrics, METRIC_COLUMNS)
        _write_csv(output_root / "fold_summary.csv", fold_summaries, [
            "run_id", "mining_run_id", "fold_id", "discovery_regions", "holdout_region",
            "candidate_count", "discovery_region_metric_rows", "status",
        ])
        status = "PASS"
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        if spark is not None:
            spark.stop()
        completed = datetime.now(timezone.utc).isoformat()
        elapsed = round(time.monotonic() - started_clock, 3)
        manifest = {
            "run_id": run_id,
            "status": status,
            "started_utc": started,
            "completed_utc": completed,
            "elapsed_seconds": elapsed,
            "source_id": fp_config["source_id"],
            "step11_artifact_id": fp_config["step11_artifact_id"],
            "input_audit_run_id": fp_config["input_audit_run_id"],
            "mining_run_id": config["mining_run_id"],
            "mining_manifest_sha256": sha256_file(mining_manifest_path),
            "config_sha256": config_hash,
            "code_sha256": code_hash,
            "resource_observations": resource,
            "candidate_universe": "S35 severity_rule_candidates per fold; no holdout rows used",
            "metric_definitions": {
                "support": "joint_count / n_region",
                "antecedent_coverage": "antecedent_count / n_region",
                "confidence": "joint_count / antecedent_count; null when antecedent_count is zero",
                "lift": "joint_count * n_region / (antecedent_count * consequent_count); null if either marginal is zero",
            },
            "stability_scoring_performed": False,
            "error": error,
            "outputs": [],
        }
        if output_root.exists():
            manifest["outputs"] = [
                {"path": p.relative_to(output_root).as_posix(), "size_bytes": p.stat().st_size, "sha256": sha256_file(p)}
                for p in sorted(x for x in output_root.rglob("*") if x.is_file() and x.name != "run_manifest.json")
            ]
            _write_json(output_root / "run_manifest.json", manifest)
    return {"run_id": run_id, "output_dir": str(output_root), "status": status, "fold_summaries": fold_summaries}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "stability_aware_extension/configs/regional_metrics_v1.json")
    args = parser.parse_args(argv)
    try:
        result = run_regional_metrics(args.config)
    except Exception as exc:
        print(f"STATUS=FAIL\nERROR={type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(f"STATUS={result['status']}")
    print(f"RUN_ID={result['run_id']}")
    print(f"OUTPUT_DIR={result['output_dir']}")
    for fold in result["fold_summaries"]:
        print(f"{fold['fold_id']}: candidates={fold['candidate_count']}, discovery_metric_rows={fold['discovery_region_metric_rows']}")
    print("HOLDOUT_EVALUATION=NOT_RUN")
    print("STABILITY_SCORING=NOT_RUN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
