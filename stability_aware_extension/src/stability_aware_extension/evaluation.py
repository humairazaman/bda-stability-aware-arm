"""Evaluate sealed S38-S39 rule selections in their held-out provinces (S40).

The module consumes locked rule IDs and original STEP-11 unresampled
transactions. It does not change rankings, thresholds, or selection budgets.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import shutil
import statistics
import sys
import time
from datetime import datetime, timezone
from functools import reduce
from operator import or_
from pathlib import Path
from typing import Any

from stability_aware_extension.spark_mining import ROOT, _load_json, _verify_upstream, sha256_file
from stability_aware_extension.regional_metrics import candidate_batch_size


class EvaluationError(RuntimeError):
    """Raised when a locked selection, holdout population, or metric fails validation."""


def exact_metrics(n: int, a: int, y: int, j: int) -> dict[str, float | None]:
    """Validate integer contingency counts and return support/confidence/lift."""
    if n <= 0 or min(a, y, j) < 0 or max(a, y, j) > n:
        raise EvaluationError("Invalid holdout contingency counts")
    if not max(0, a + y - n) <= j <= min(a, y):
        raise EvaluationError("Holdout joint count violates contingency-table bounds")
    return {
        "antecedent_coverage": a / n,
        "support": j / n,
        "confidence": j / a if a else None,
        "lift": (j * n) / (a * y) if a and y else None,
    }


def rule_evaluation(n: int, a: int, y: int, j: int, floor: dict[str, Any]) -> dict[str, Any]:
    """Apply prespecified evidence and positive-lift criteria to one rule."""
    metrics = exact_metrics(n, a, y, j)
    support_floor = j * int(floor["min_support_denominator"]) >= n * int(floor["min_support_numerator"])
    evidence = a >= int(floor["min_antecedent_count"]) and j >= int(floor["min_joint_count"]) and support_floor
    positive_lift = a > 0 and y > 0 and j * n > a * y
    evaluable = metrics["confidence"] is not None and metrics["lift"] is not None
    if evidence and positive_lift:
        status = "RETAINED"
    elif not evaluable:
        status = "UNDEFINED_METRIC"
    elif not evidence:
        status = "BELOW_EVIDENCE_FLOOR"
    else:
        status = "LIFT_NOT_ABOVE_ONE"
    return {
        "antecedent_coverage": metrics["antecedent_coverage"],
        "support": metrics["support"],
        "confidence": metrics["confidence"],
        "lift": metrics["lift"],
        "support_floor_qualified": support_floor,
        "evidence_qualified": evidence,
        "positive_lift": positive_lift,
        "evaluable": evaluable,
        "retained": evidence and positive_lift,
        "evaluation_status": status,
    }


def method_summary(rule_rows: list[dict[str, Any]], k_eff: int, coverage_count: int | None, n_holdout: int,
                   duplicate_event_ids: int, duplicate_event_rows: int, duplicate_covered_rows: int | None) -> dict[str, Any]:
    """Summarize one locked method selection with explicit denominators."""
    selected_count = len(rule_rows)
    evaluable = [row for row in rule_rows if row["evaluable"]]
    support_values = [row["support"] for row in rule_rows if row["support"] is not None]
    confidence_values = [row["confidence"] for row in evaluable if row["confidence"] is not None]
    lift_values = [row["lift"] for row in evaluable if row["lift"] is not None]
    confidence_shifts = [row["confidence"] - row["pooled_discovery_confidence"] for row in rule_rows
                         if row.get("confidence") is not None and row.get("pooled_discovery_confidence") is not None]
    lift_shifts = [row["lift"] - row["pooled_discovery_lift"] for row in rule_rows
                   if row.get("lift") is not None and row.get("pooled_discovery_lift") is not None]
    retained_count = sum(bool(row["retained"]) for row in rule_rows)
    support_count = sum(bool(row["support_floor_qualified"]) for row in rule_rows)
    return {
        "selected_count": selected_count,
        "k_eff_denominator": k_eff,
        "retained_count": retained_count,
        "retention_fraction_of_k_eff": retained_count / k_eff if k_eff else None,
        "evaluable_count": len(evaluable),
        "evaluable_fraction": len(evaluable) / selected_count if selected_count else None,
        "support_floor_qualified_count": support_count,
        "support_floor_qualified_fraction": support_count / selected_count if selected_count else None,
        "mean_holdout_support": statistics.fmean(support_values) if support_values else None,
        "median_holdout_support": statistics.median(support_values) if support_values else None,
        "mean_holdout_confidence": statistics.fmean(confidence_values) if confidence_values else None,
        "median_holdout_confidence": statistics.median(confidence_values) if confidence_values else None,
        "mean_holdout_lift": statistics.fmean(lift_values) if lift_values else None,
        "median_holdout_lift": statistics.median(lift_values) if lift_values else None,
        "median_signed_confidence_shift": statistics.median(confidence_shifts) if confidence_shifts else None,
        "median_absolute_confidence_shift": statistics.median(abs(x) for x in confidence_shifts) if confidence_shifts else None,
        "median_signed_lift_shift": statistics.median(lift_shifts) if lift_shifts else None,
        "median_absolute_lift_shift": statistics.median(abs(x) for x in lift_shifts) if lift_shifts else None,
        "predictive_antecedent_coverage": coverage_count / n_holdout if coverage_count is not None and n_holdout else None,
        "n_holdout": n_holdout,
        "duplicate_event_id_count": duplicate_event_ids,
        "duplicate_event_row_count": duplicate_event_rows,
        "duplicate_event_antecedent_covered_rows": duplicate_covered_rows,
        "duplicate_event_antecedent_coverage": duplicate_covered_rows / duplicate_event_rows if duplicate_covered_rows is not None and duplicate_event_rows else None,
        "status": "INFEASIBLE_EMPTY_SELECTION" if k_eff == 0 else "PASS",
    }


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("\n", encoding="utf-8")
        return
    fields = list(rows[0])
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: "null" if value is None else value for key, value in row.items()})


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _verify_selection_run(selection_root: Path, manifest: dict[str, Any], run_id: str) -> None:
    if manifest.get("status") != "PASS" or manifest.get("holdout_evaluation_performed") is not False:
        raise EvaluationError("Selection input must be a PASS discovery-only run")
    if manifest.get("run_id") != run_id:
        raise EvaluationError("Selection run ID does not match configured run ID")
    for relative in ("selection_audit.csv", "selection_summary.csv", "selection_lock.json"):
        entry = next((item for item in manifest.get("outputs", []) if item.get("path") == relative), None)
        path = selection_root / relative
        if entry is None or not path.is_file() or path.stat().st_size != entry["size_bytes"] or sha256_file(path) != entry["sha256"]:
            raise EvaluationError(f"Selection input missing or fingerprint mismatch: {relative}")


def _resource_observation(settings: dict[str, Any]) -> dict[str, float]:
    lines = Path("/proc/meminfo").read_text(encoding="ascii").splitlines()
    available = int(next(line.split()[1] for line in lines if line.startswith("MemAvailable:"))) / (1024**2)
    disk = shutil.disk_usage(ROOT).free / (1024**3)
    if available < settings["min_available_memory_gib"] or disk < settings["min_free_disk_gib"]:
        raise EvaluationError(f"Resource gate failed: MemAvailable={available:.3f} GiB, free_disk={disk:.3f} GiB")
    return {"mem_available_gib_before_spark": round(available, 3), "free_disk_gib_before_spark": round(disk, 3)}


def run_evaluation(config_path: Path) -> dict[str, Any]:
    config = _load_json(config_path)
    selection_config_path = ROOT / config["selection_config"]
    selection_config = _load_json(selection_config_path)
    selection_root = ROOT / selection_config["output_root"] / config["selection_run_id"]
    selection_manifest_path = selection_root / "run_manifest.json"
    selection_manifest = _load_json(selection_manifest_path)
    _verify_selection_run(selection_root, selection_manifest, config["selection_run_id"])
    if selection_manifest.get("config_sha256") != sha256_file(selection_config_path):
        raise EvaluationError("Selection configuration changed after the selected IDs were locked")
    lock = _load_json(selection_root / "selection_lock.json")
    if lock.get("run_id") != config["selection_run_id"] or lock.get("source_id") != selection_manifest.get("source_id"):
        raise EvaluationError("Selection lock identity or provenance differs from its manifest")

    # Reconstruct expected, verified fold populations from the existing S33-S34/S35 context.
    selection_metrics_config = _load_json(ROOT / selection_config["regional_metrics_config"])
    metrics_root = ROOT / selection_metrics_config["output_root"] / selection_config["regional_metrics_run_id"]
    metrics_manifest_path = metrics_root / "run_manifest.json"
    if sha256_file(metrics_manifest_path) != selection_manifest.get("regional_metrics_manifest_sha256"):
        raise EvaluationError("Regional-metrics manifest differs from the input used to create the selection lock")
    fp_config_path = ROOT / selection_metrics_config["fp_growth_config"]
    fp_config = _load_json(fp_config_path)
    audit, step11, verified_folds = _verify_upstream(fp_config, fp_config_path)
    folds_by_id = {fold["fold_id"]: fold for fold in verified_folds}
    if set(lock.get("folds", {})) != set(folds_by_id):
        raise EvaluationError("Selection lock must contain exactly the three verified folds")

    audit_rows = _read_csv(selection_root / "selection_audit.csv")
    audit_by_fold: dict[str, dict[str, dict[str, str]]] = {}
    for row in audit_rows:
        audit_by_fold.setdefault(row["fold_id"], {})[row["rule_id"]] = row

    methods: dict[str, dict[str, list[str]]] = {}
    selected_candidates: dict[str, dict[str, dict[str, Any]]] = {}
    for fold_id, fold_lock in lock["folds"].items():
        four = fold_lock["four_method_selected_rule_ids"]
        three = fold_lock["three_ranker_selected_rule_ids"]
        expected_four = int(fold_lock["summary"]["k_eff_four_methods"])
        expected_three = int(fold_lock["summary"]["k_eff_three_rankers"])
        if set(four) != {"stability", "pooled_confidence", "pooled_lift", "confidence_filter_support"}:
            raise EvaluationError(f"Unexpected four-method selector set for {fold_id}")
        if set(three) != {"stability", "pooled_confidence", "pooled_lift"}:
            raise EvaluationError(f"Unexpected three-ranker selector set for {fold_id}")
        methods[fold_id] = {f"four_method:{name}": ids for name, ids in four.items()}
        methods[fold_id].update({f"three_ranker:{name}": ids for name, ids in three.items()})
        by_id: dict[str, dict[str, Any]] = {}
        for method, ids in methods[fold_id].items():
            expected = expected_four if method.startswith("four_method:") else expected_three
            if len(ids) != expected or len(ids) != len(set(ids)):
                raise EvaluationError(f"Locked selection count or uniqueness mismatch: {fold_id}/{method}")
            for rule_id in ids:
                row = audit_by_fold.get(fold_id, {}).get(rule_id)
                if row is None or row.get("primary_eligible") != "True":
                    raise EvaluationError(f"Selected rule is absent or not primary-eligible: {fold_id}/{rule_id}")
                antecedent = json.loads(row["antecedent"])
                consequent = json.loads(row["consequent"])
                if not 1 <= len(antecedent) <= 3 or len(antecedent) != len(set(antecedent)) or len(consequent) != 1:
                    raise EvaluationError(f"Invalid locked candidate structure: {fold_id}/{rule_id}")
                by_id[rule_id] = {
                    "rule_id": rule_id,
                    "antecedent": antecedent,
                    "consequent": consequent,
                    "severity_label": row["severity_label"],
                    "pooled_discovery_confidence": float(row["pooled_confidence"]),
                    "pooled_discovery_lift": float(row["pooled_lift"]),
                }
        if len(by_id) > int(config["max_selected_candidates_per_fold"]):
            raise EvaluationError(f"Unique selected candidate count exceeds cap for {fold_id}: {len(by_id)}")
        selected_candidates[fold_id] = by_id

    resource = _resource_observation(config["spark"])
    selection_manifest_sha = sha256_file(selection_manifest_path)
    config_sha = sha256_file(config_path)
    code_sha = sha256_file(Path(__file__))
    run_id = f"evaluation-{config['config_id']}-{selection_manifest['source_id'][:12]}-cfg-{config_sha[:10]}-code-{code_sha[:10]}"
    output_root = ROOT / config["output_root"] / run_id
    if output_root.exists():
        raise EvaluationError(f"Refusing to overwrite existing evaluation run: {output_root}")
    output_root.mkdir(parents=True)
    event_dir = output_root / "spark-events"
    event_dir.mkdir()
    started = datetime.now(timezone.utc).isoformat()
    start_clock = time.monotonic()
    spark = None
    status = "FAILED"
    error = None
    rule_output: list[dict[str, Any]] = []
    summary_output: list[dict[str, Any]] = []
    class_output: list[dict[str, Any]] = []
    floor = config["evidence_floor"]
    try:
        from pyspark.sql import SparkSession
        from pyspark.sql import functions as F
        from pyspark.sql.types import ArrayType, StringType, StructField, StructType
        settings = config["spark"]
        spark = (
            SparkSession.builder.appName("BDA-EXT-S40-locked-holdout-evaluation")
            .master(settings["master"])
            .config("spark.driver.memory", settings["driver_memory"])
            .config("spark.sql.shuffle.partitions", str(settings["shuffle_partitions"]))
            .config("spark.ui.enabled", "false")
            .config("spark.sql.warehouse.dir", "/tmp/bda-extension-spark-warehouse")
            .config("spark.eventLog.enabled", str(settings["event_log"]).lower())
            .config("spark.eventLog.dir", event_dir.resolve().as_uri())
            .getOrCreate()
        )
        spark.sparkContext.setLogLevel("WARN")
        source = spark.read.parquet(str(ROOT / fp_config["items_path"]))
        required = {"source_id", "source_row_id", "source_event_id", "region", "severity_label", "items"}
        if required - set(source.columns):
            raise EvaluationError(f"STEP-11 item schema missing columns: {sorted(required - set(source.columns))}")
        if source.schema["items"].dataType.simpleString() != "array<string>":
            raise EvaluationError("STEP-11 items field must be array<string>")
        candidate_schema = StructType([
            StructField("rule_id", StringType(), False),
            StructField("antecedent", ArrayType(StringType(), False), False),
            StructField("consequent", ArrayType(StringType(), False), False),
            StructField("severity_label", StringType(), False),
            StructField("pooled_discovery_confidence", StringType(), False),
            StructField("pooled_discovery_lift", StringType(), False),
        ])
        for fold_id in sorted(folds_by_id):
            fold = folds_by_id[fold_id]
            holdout_region = fold["holdout_region"]
            candidate_map = selected_candidates[fold_id]
            holdout = source.where(F.col("region") == holdout_region).select(
                "source_row_id", "source_event_id", "severity_label", "items"
            )
            n_holdout = holdout.count()
            expected_n = int(fold["holdout_rows"])
            if n_holdout != expected_n:
                raise EvaluationError(f"Holdout population mismatch for {fold_id}: {n_holdout} != {expected_n}")
            if holdout.select("source_row_id").distinct().count() != n_holdout:
                raise EvaluationError(f"Duplicate source_row_id in held-out population: {fold_id}")

            duplicate_ids = holdout.where(F.col("source_event_id").isNotNull()).groupBy("source_event_id").count().where(F.col("count") > 1)
            duplicate_event_id_count = duplicate_ids.count()
            duplicate_event_rows = holdout.join(duplicate_ids.select("source_event_id"), on="source_event_id", how="left_semi").count()
            holdout_severity_counts = {row["severity_label"]: row["count"] for row in holdout.groupBy("severity_label").count().collect()}

            candidate_rows = list(candidate_map.values())
            batch_size = candidate_batch_size(
                int(config["candidate_batch_size"]),
                int(config["max_candidate_transaction_pairs"]),
                n_holdout,
            )
            per_rule: dict[str, dict[str, int]] = {}
            for offset in range(0, len(candidate_rows), batch_size):
                batch = candidate_rows[offset:offset + batch_size]
                candidate_df = spark.createDataFrame([
                    (c["rule_id"], c["antecedent"], c["consequent"], c["severity_label"],
                     str(c["pooled_discovery_confidence"]), str(c["pooled_discovery_lift"])) for c in batch
                ], schema=candidate_schema)
                joined = candidate_df.crossJoin(holdout.select("items"))
                antecedent = F.size(F.array_except(F.col("antecedent"), F.col("items"))) == 0
                consequent = F.array_contains(F.col("items"), F.element_at(F.col("consequent"), 1))
                counts = joined.groupBy("rule_id").agg(
                    F.sum(F.when(antecedent, 1).otherwise(0)).cast("long").alias("antecedent_count"),
                    F.sum(F.when(consequent, 1).otherwise(0)).cast("long").alias("consequent_count"),
                    F.sum(F.when(antecedent & consequent, 1).otherwise(0)).cast("long").alias("joint_count"),
                ).collect()
                per_rule.update({row["rule_id"]: row.asDict() for row in counts})

            evaluated: dict[str, dict[str, Any]] = {}
            for rule_id, candidate in candidate_map.items():
                counts = per_rule.get(rule_id, {})
                a = int(counts.get("antecedent_count") or 0)
                y = int(counts.get("consequent_count") or 0)
                j = int(counts.get("joint_count") or 0)
                result = rule_evaluation(n_holdout, a, y, j, floor)
                record = {
                    "fold_id": fold_id,
                    "source_id": selection_manifest["source_id"],
                    "step11_artifact_id": selection_manifest["step11_artifact_id"],
                    "holdout_region": holdout_region,
                    "rule_id": rule_id,
                    "antecedent": json.dumps(candidate["antecedent"], ensure_ascii=False, separators=(",", ":")),
                    "consequent": json.dumps(candidate["consequent"], ensure_ascii=False, separators=(",", ":")),
                    "severity_label": candidate["severity_label"],
                    "n_holdout": n_holdout,
                    "antecedent_count": a,
                    "consequent_count": y,
                    "joint_count": j,
                    "pooled_discovery_confidence": candidate["pooled_discovery_confidence"],
                    "pooled_discovery_lift": candidate["pooled_discovery_lift"],
                    **result,
                }
                evaluated[rule_id] = record
                rule_output.append(record)

            method_lists = methods[fold_id]
            for method_key, selected_ids in sorted(method_lists.items()):
                chosen = [evaluated[rule_id] for rule_id in selected_ids]
                antecedents = sorted({tuple(candidate_map[rule_id]["antecedent"]) for rule_id in selected_ids})
                expressions = [F.size(F.array_except(F.array(*[F.lit(token) for token in tokens]), F.col("items"))) == 0 for tokens in antecedents]
                coverage_count = holdout.where(reduce(or_, expressions)).count() if expressions else 0
                duplicate_covered = (
                    holdout.join(duplicate_ids.select("source_event_id"), on="source_event_id", how="left_semi")
                    .where(reduce(or_, expressions)).count()
                    if expressions and duplicate_event_rows else (0 if duplicate_event_rows else None)
                )
                if method_key.startswith("four_method:"):
                    k_eff = int(lock["folds"][fold_id]["summary"]["k_eff_four_methods"])
                else:
                    k_eff = int(lock["folds"][fold_id]["summary"]["k_eff_three_rankers"])
                summary = method_summary(chosen, k_eff, coverage_count, n_holdout, duplicate_event_id_count, duplicate_event_rows, duplicate_covered)
                summary_output.append({"fold_id": fold_id, "holdout_region": holdout_region, "method": method_key, **summary})
                for label in ("FATAL", "MAJOR", "MINOR"):
                    selected_class = [row for row in chosen if row["severity_label"] == label]
                    class_output.append({
                        "fold_id": fold_id,
                        "holdout_region": holdout_region,
                        "method": method_key,
                        "severity_label": label,
                        "holdout_population_count": int(holdout_severity_counts.get(label, 0)),
                        "selected_count": len(selected_class),
                        "retained_count": sum(bool(row["retained"]) for row in selected_class),
                        "retention_fraction": (sum(bool(row["retained"]) for row in selected_class) / len(selected_class)) if selected_class else None,
                    })
        _write_csv(output_root / "holdout_rule_metrics.csv", rule_output)
        _write_csv(output_root / "selection_evaluation.csv", summary_output)
        _write_csv(output_root / "severity_evaluation.csv", class_output)
        status = "PASS"
    except Exception as exc:
        error = f"{type(exc).__name__}: {exc}"
        raise
    finally:
        if spark is not None:
            spark.stop()
        if output_root.exists():
            completed = datetime.now(timezone.utc).isoformat()
            manifest = {
                "run_id": run_id,
                "status": status,
                "started_utc": started,
                "completed_utc": completed,
                "elapsed_seconds": round(time.monotonic() - start_clock, 3),
                "source_id": selection_manifest["source_id"],
                "step11_artifact_id": selection_manifest["step11_artifact_id"],
                "selection_run_id": config["selection_run_id"],
                "selection_manifest_sha256": selection_manifest_sha,
                "selection_lock_sha256": sha256_file(selection_root / "selection_lock.json"),
                "config_sha256": config_sha,
                "code_sha256": code_sha,
                "resource_observations": resource,
                "evidence_floor": floor,
                "holdout_evaluation_performed": True,
                "stability_scoring_performed": False,
                "error": error,
                "outputs": [
                    {"path": path.relative_to(output_root).as_posix(), "size_bytes": path.stat().st_size, "sha256": sha256_file(path)}
                    for path in sorted(x for x in output_root.rglob("*") if x.is_file() and x.name != "run_manifest.json")
                ],
            }
            _write_json(output_root / "run_manifest.json", manifest)
    return {"run_id": run_id, "output_dir": str(output_root), "status": status, "fold_count": len(folds_by_id)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "stability_aware_extension/configs/evaluation_v1.json")
    args = parser.parse_args(argv)
    try:
        result = run_evaluation(args.config)
    except Exception as exc:
        print(f"STATUS=FAIL\nERROR={type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(f"STATUS={result['status']}")
    print(f"RUN_ID={result['run_id']}")
    print(f"OUTPUT_DIR={result['output_dir']}")
    print(f"FOLDS={result['fold_count']}")
    print("SELECTION_LOCK=UNCHANGED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
