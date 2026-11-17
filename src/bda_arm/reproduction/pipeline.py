"""S26–S28 paper-path audit, sampler diagnostic, Apriori and CAR runner."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import resource
import sys
import time
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from bda_arm.reproduction.apriori import run_apriori
from bda_arm.reproduction.car_rules import iter_class_rules, passes_confidence, passes_lift
from bda_arm.reproduction.resampling import run_smotetomek_diagnostic, verify_staged_composite_parity
from bda_arm.shared.artifacts import ManifestError, load_manifest, verify_manifest_sources


ROOT = Path(__file__).resolve().parents[3]
CONFIG_PATH = ROOT / "configs/paper_reproduction.yaml"
PAPER_TARGET_PATH = ROOT / "experiments/paper_targets.yaml"
SOURCE_MANIFEST_PATH = ROOT / "artifacts/manifests/raw_sources.json"
STEP11_MANIFEST_PATTERN = "paper_input_*79e4fe83.json"
PROVINCES = ("BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA")
FACTOR_ORDER = ("time", "road", "month", "vehicle", "location", "collision", "cause", "weather")


class PipelineError(RuntimeError):
    """Raised when a source artifact, runtime guard, or output invariant fails."""


def _json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _mem_available_gib() -> float:
    for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) / (1024 * 1024)
    return float("nan")


def _proc_rss_mib() -> float:
    try:
        for line in Path("/proc/self/status").read_text(encoding="ascii").splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) / 1024
    except OSError:
        pass
    return float("nan")


def _peak_rss_mib() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def _load_context() -> tuple[dict, dict, dict, Path, str, Path]:
    config = _json(CONFIG_PATH)
    targets = _json(PAPER_TARGET_PATH)
    source_manifest = load_manifest(SOURCE_MANIFEST_PATH)
    verify_manifest_sources(source_manifest)
    matches = sorted((ROOT / "artifacts/manifests").glob(STEP11_MANIFEST_PATTERN))
    if len(matches) != 1:
        raise PipelineError(f"Expected exactly one corrected STEP-11 input manifest; found {len(matches)}")
    step11_path = matches[0]
    step11 = _json(step11_path)
    if source_manifest["source_id"] != config["source_id"] or step11.get("source_id") != config["source_id"]:
        raise PipelineError("Source ID differs across raw manifest, STEP-11 input manifest, and run config")
    if step11.get("paper_experiment_ready") is not False:
        raise PipelineError("STEP-11 manifest no longer reports the expected paper-equivalence gate")
    if step11.get("mapping_id") != config["category_mapping_id"]:
        raise PipelineError("STEP-11 mapping ID differs from the reproduction config")
    for group in ("provincial", "categorical", "transactions"):
        root = Path(step11["outputs"][group])
        entries = step11["data_files"][group]
        for entry in entries:
            path = root / entry["path"]
            if not path.is_file() or path.stat().st_size != entry["size_bytes"] or _sha256(path) != entry["sha256"]:
                raise PipelineError(f"STEP-11 output fingerprint mismatch: {path}")
    for group in ("results", "visualizations"):
        root = Path(step11["outputs"][group])
        entries = step11["result_files"] if group == "results" else step11["visualization_files"]
        for entry in entries:
            path = root / entry["path"]
            if not path.is_file() or path.stat().st_size != entry["size_bytes"] or _sha256(path) != entry["sha256"]:
                raise PipelineError(f"STEP-11 output fingerprint mismatch: {path}")
    code_paths = sorted((ROOT / "src/bda_arm/reproduction").glob("*.py"))
    code_digest = hashlib.sha256()
    for path in code_paths:
        code_digest.update(path.relative_to(ROOT).as_posix().encode("utf-8") + b"\0")
        code_digest.update(path.read_bytes())
    code_digest.update((ROOT / "src/bda_arm/shared/metrics.py").read_bytes())
    config_hash = _sha256(CONFIG_PATH)
    run_id = f"source-{source_manifest['source_id']}__{config['config_id']}__{code_digest.hexdigest()[:12]}"
    run_root = ROOT / "results/paper_reproduction" / run_id
    manifest_out = ROOT / "artifacts/manifests" / f"paper_run_{run_id}.json"
    return config, targets, step11, step11_path, run_id, run_root


def _spark_session():
    from pyspark.sql import SparkSession

    spark = (SparkSession.builder.appName("bda-step12-paper-input-audit")
             .master("local[2]").config("spark.driver.memory", "1g")
             .config("spark.sql.shuffle.partitions", "2")
             .config("spark.ui.enabled", "false").getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def _audit_input(step11: dict, run_root: Path) -> dict:
    from pyspark.sql import functions as F

    selected_path = Path(step11["outputs"]["categorical"]) / "records"
    onehot_path = Path(step11["outputs"]["transactions"]) / "onehot"
    spark = _spark_session()
    mem_before = _mem_available_gib()
    rss_before = _peak_rss_mib()
    started = time.monotonic()
    try:
        categorical = spark.read.parquet(str(selected_path))
        onehot = spark.read.parquet(str(onehot_path))
        selected_count, mining_count = categorical.count(), onehot.count()
        if selected_count != int(step11["row_counts"]["selected_province_records"]):
            raise PipelineError("Categorical row count differs from STEP-11 manifest")
        if mining_count != int(step11["row_counts"]["item_array_records"]):
            raise PipelineError("One-hot row count differs from STEP-11 manifest")
        eligible_expr = (
            (F.col("source_year") >= 2020)
            & F.col("severity_label").isNotNull()
            & F.col("time_parse_status").isin("valid", "missing")
            & F.col("month_parse_status").isin("valid", "missing")
            & F.col("category_road").isNotNull()
            & F.col("category_vehicle").isNotNull()
        )
        recomputed = categorical.where(eligible_expr).count()
        if recomputed != mining_count:
            raise PipelineError(f"STEP-11 eligibility gate mismatch: categorical={recomputed}, onehot={mining_count}")
        reason = (F.when(F.col("source_year") < 2020, "pre_2020_source_year")
                  .when(F.col("severity_label").isNull(), "unclassified_severity")
                  .when(~F.col("time_parse_status").isin("valid", "missing"), "invalid_time_parse")
                  .when(~F.col("month_parse_status").isin("valid", "missing"), "invalid_month_parse")
                  .when(F.col("category_road").isNull(), "missing_road_category")
                  .when(F.col("category_vehicle").isNull(), "missing_vehicle_category")
                  .otherwise("eligible"))
        exclusive_reasons = [row.asDict() for row in categorical.withColumn("eligibility_reason", reason)
                             .groupBy("eligibility_reason").count().orderBy("eligibility_reason").collect()]
        flag_exprs = [
            F.sum((F.col("source_year") < 2020).cast("long")).alias("pre_2020_source_year"),
            F.sum(F.col("severity_label").isNull().cast("long")).alias("unclassified_severity"),
            F.sum((~F.col("time_parse_status").isin("valid", "missing")).cast("long")).alias("invalid_time_parse"),
            F.sum((~F.col("month_parse_status").isin("valid", "missing")).cast("long")).alias("invalid_month_parse"),
            F.sum(F.col("category_road").isNull().cast("long")).alias("missing_road_category"),
            F.sum(F.col("category_vehicle").isNull().cast("long")).alias("missing_vehicle_category"),
            F.sum(eligible_expr.cast("long")).alias("eligible_by_frozen_gate"),
        ]
        overlapping_flags = categorical.agg(*flag_exprs).first().asDict()
        province_counts = [row.asDict() for row in onehot.groupBy("region", "y").count().orderBy("region", "y").collect()]
        year_counts = [row.asDict() for row in onehot.groupBy("source_year", "region", "y").count().orderBy("source_year", "region", "y").collect()]
        unique_ids = onehot.select("source_row_id").distinct().count()
        if unique_ids != mining_count:
            raise PipelineError("Mining input source_row_id values are not unique")
        distinct_classes = onehot.groupBy("region").agg(F.countDistinct("y").alias("classes")).collect()
        if any(row["classes"] != 3 for row in distinct_classes):
            raise PipelineError("Every province must have all three severity classes before k=5 sampling")
        factors = []
        for factor in FACTOR_ORDER:
            col = f"category_{factor}"
            factors.append({
                "factor": factor,
                "missing_or_unavailable_eligible_rows": onehot.where(F.col(col).isNull()).count(),
                "present_eligible_rows": onehot.where(F.col(col).isNotNull()).count(),
            })
        event_dups = (onehot.where((F.col("source_year") == 2023) & F.col("source_event_id").isNotNull())
                      .groupBy("region", "source_event_id").count().where(F.col("count") > 1)
                      .groupBy("region").agg(F.count("*").alias("duplicate_id_groups"),
                                              F.sum(F.col("count") - 1).alias("duplicate_id_excess_rows")))
        duplicate_ids_eligible = [row.asDict() for row in event_dups.orderBy("region").collect()]
        audit = {
            "status": "VALIDATED",
            "source_id": step11["source_id"],
            "step11_artifact_id": step11["artifact_id"],
            "selected_source_records": selected_count,
            "transaction_eligible_records": mining_count,
            "selected_noneligible_records": selected_count - mining_count,
            "recomputed_gate_count": recomputed,
            "source_row_ids_unique": unique_ids == mining_count,
            "province_class_counts": province_counts,
            "province_year_class_counts": year_counts,
            "mutually_exclusive_eligibility_partition": exclusive_reasons,
            "overlapping_exclusion_flags": overlapping_flags,
            "eligible_factor_missingness": factors,
            "eligible_2023_duplicate_event_ids": duplicate_ids_eligible,
            "meaning_and_information_loss": {
                "2019_selected_records": "excluded from labeled mining because year<2020 and injury subtype fields absent; no zero fill",
                "missing_predictor_categories": "retained as all-zero factor blocks in X and omitted from item arrays; no imputation",
                "sampling_labels": "event/source-record severity labels, not affected-person counts",
                "original_event_identity": "unresolved; no event-ID deduplication",
                "location_collision_grouping": "author maps unavailable; exact independent identity tokens remain",
                "predictor_dimensions": 185,
                "published_dimension_target": 132,
            },
            "timing_seconds": round(time.monotonic() - started, 4),
            "wsl_mem_available_gib_before": mem_before,
            "wsl_mem_available_gib_after_spark": _mem_available_gib(),
            "python_max_rss_mib": round(_peak_rss_mib(), 3),
            "spark_master": "local[2]",
            "spark_driver_memory": "1g",
            "spark_shuffle_partitions": 2,
            "cache_used": False,
        }
        if mining_count != 10656 or selected_count != 23862:
            raise PipelineError(f"Expected frozen STEP-11 populations 23,862/10,656; observed {selected_count}/{mining_count}")
        _write_json(run_root / "input_audit.json", audit)
        return audit
    finally:
        spark.stop()


def _get_province_frame(step11: dict, province: str, expected_rows: int) -> pd.DataFrame:
    from pyspark.sql import functions as F

    onehot_path = Path(step11["outputs"]["transactions"]) / "onehot"
    spark = _spark_session()
    try:
        source = spark.read.parquet(str(onehot_path)).where(F.col("region") == province)
        count = source.count()
        if count != expected_rows:
            raise PipelineError(f"Expected {expected_rows} {province} rows; found {count}")
        ordered = source.orderBy("source_year", "source_record_number", "source_row_id")
        frame = ordered.toPandas()
    finally:
        spark.stop()
    if frame["source_row_id"].duplicated().any():
        raise PipelineError(f"Duplicate source_row_id values in {province} mining input")
    return frame


def _factor_groups(vocabulary: dict, feature_tokens: list[str]) -> dict[str, list[int]]:
    lookup = {token: index for index, token in enumerate(feature_tokens)}
    groups = {factor: [] for factor in FACTOR_ORDER}
    for feature in vocabulary["features"]:
        token = feature["token"]
        if token not in lookup:
            raise PipelineError(f"Vocabulary token is not an encoded feature: {token}")
        groups[feature["factor"]].append(lookup[token])
    return {factor: indices for factor, indices in groups.items() if indices}


def _write_rule_outputs(root: Path, family: str, itemset_counts: dict, population_count: int, confidence: float) -> dict:
    output = root / f"{family}_conf_{str(confidence).replace('.', '_')}.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["rule_id", "family", "antecedent", "consequent", "severity", "union", "n_antecedent", "n_consequent", "n_joint", "population_count", "support", "confidence", "lift", "lift_gt_1"]
    seen = set()
    total_yielded = confidence_count = lift_count = 0
    counts_by_class = Counter()
    examples: list[dict] = []
    with output.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        for rule in iter_class_rules(itemset_counts, population_count, family):
            total_yielded += 1
            if rule["rule_id"] in seen:
                raise PipelineError(f"Duplicate canonical rule in {family}")
            seen.add(rule["rule_id"])
            if not passes_confidence(rule, confidence, inclusive=True):
                continue
            confidence_count += 1
            lift_ok = passes_lift(rule, 1.0, strict=True)
            lift_count += int(lift_ok)
            counts_by_class[rule["severity"]] += 1
            row = {
                "rule_id": rule["rule_id"], "family": family,
                "antecedent": "&".join(rule["antecedent"]), "consequent": "&".join(rule["consequent"]),
                "severity": rule["severity"], "union": "&".join(rule["union"]),
                "n_antecedent": rule["n_antecedent"], "n_consequent": rule["n_consequent"],
                "n_joint": rule["n_joint"], "population_count": rule["population_count"],
                "support": float(rule["support"]), "confidence": float(rule["confidence"]),
                "lift": float(rule["lift"]), "lift_gt_1": lift_ok,
            }
            writer.writerow(row)
            if len(examples) < 500:
                examples.append(row)
    examples.sort(key=lambda row: (-row["confidence"], -row["lift"], row["antecedent"], row["consequent"]))
    summary = {
        "family": family,
        "proper_class_partitions_enumerated": total_yielded,
        "raw_rules_after_inclusive_confidence": confidence_count,
        "eligible_after_strict_lift_gt_1_before_pruning": lift_count,
        "by_severity_after_confidence": dict(sorted(counts_by_class.items())),
        "rule_file": str(output),
        "sample_rules_top_20": examples[:20],
        "pruning": "NOT_RUN; reserved for BDA-STEP-13",
    }
    _write_json(root / f"{family}_summary.json", summary)
    return summary


def _write_itemsets(path: Path, itemsets: list[tuple[str, ...]], counts: dict[tuple[str, ...], int], population_count: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["itemset", "length", "support_count", "population_count", "support"])
        writer.writeheader()
        for items in itemsets:
            count = counts[items]
            writer.writerow({
                "itemset": json.dumps(items, ensure_ascii=False, separators=(",", ":")),
                "length": len(items), "support_count": count,
                "population_count": population_count, "support": count / population_count,
            })


def _write_diagnostic_npz(path: Path, result, feature_tokens: list[str], row_ids: np.ndarray, province: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        path,
        X_after_smote=result.X_smote,
        y_after_smote=result.y_smote,
        X_after_tomek=result.X_cleaned,
        y_after_tomek=result.y_cleaned,
        retained_smote_indices=result.retained_smote_indices,
        feature_tokens=np.asarray(feature_tokens, dtype=str),
        original_source_row_ids=np.asarray(row_ids, dtype=str),
        province=np.asarray([province], dtype=str),
    )


def _write_lineage(path: Path, result, row_ids: np.ndarray, event_ids: np.ndarray, run_id: str, province: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        fields = ["cleaned_row_ordinal", "smote_output_index", "record_kind", "source_row_id", "source_event_id", "synthetic_row_id", "parent_indices"]
        writer = csv.DictWriter(stream, fieldnames=fields)
        writer.writeheader()
        for out_index, smote_index in enumerate(result.retained_smote_indices):
            smote_index = int(smote_index)
            if smote_index < len(row_ids):
                writer.writerow({
                    "cleaned_row_ordinal": out_index,
                    "smote_output_index": smote_index,
                    "record_kind": "original",
                    "source_row_id": row_ids[smote_index],
                    "source_event_id": event_ids[smote_index] or "",
                    "synthetic_row_id": "",
                    "parent_indices": "NOT_APPLICABLE",
                })
            else:
                writer.writerow({
                    "cleaned_row_ordinal": out_index,
                    "smote_output_index": smote_index,
                    "record_kind": "synthetic",
                    "source_row_id": "",
                    "source_event_id": "",
                    "synthetic_row_id": f"{run_id}:{province}:smote-index-{smote_index}",
                    "parent_indices": "NOT_EXPOSED_BY_SAMPLER",
                })


def _write_class_figure(path: Path, comparison_rows: list[dict]) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    path.parent.mkdir(parents=True, exist_ok=True)
    regions = list(PROVINCES)
    classes = ["FATAL", "MAJOR", "MINOR"]
    sources = ["original_unresampled", "smote_tomek_diagnostic", "paper_table_iii"]
    colors = {"original_unresampled": "#527da8", "smote_tomek_diagnostic": "#d18b32", "paper_table_iii": "#4b9368"}
    values = {(r["region"], r["source"], r["severity"]): r["count"] for r in comparison_rows}
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.6), sharey=False)
    for ax, region in zip(axes, regions, strict=True):
        width = 0.23
        xbase = np.arange(len(classes))
        for source_index, source in enumerate(sources):
            heights = [values.get((region, source, severity), 0) for severity in classes]
            ax.bar(xbase + (source_index - 1) * width, heights, width,
                   label=source.replace("_", " "), color=colors[source])
        ax.set_title(region.replace("_", " "))
        ax.set_xticks(xbase, classes, rotation=20)
        ax.set_ylabel("Count (population units differ by source)")
        ax.grid(axis="y", alpha=0.2)
    axes[-1].legend(fontsize=7, loc="upper right")
    fig.suptitle("Local source-record classes, SMOTE-Tomek diagnostic, and published Table III")
    fig.text(0.5, 0.01, "Local original/synthetic counts are source-record rows; Table III units/snapshot equivalence are unresolved. Synthetic rows are invalid for categorical mining.", ha="center", fontsize=8)
    fig.tight_layout(rect=(0, 0.04, 1, 0.94))
    fig.savefig(path, format="svg", metadata={"Date": None, "Creator": "BDA-STEP-12"})
    plt.close(fig)


def _update_combined_manifest(manifest_path: Path, run_id: str, source_id: str, step11_id: str, config: dict, audit: dict) -> dict:
    existing = _json(manifest_path) if manifest_path.is_file() else {}
    manifest = {
        "manifest_version": 1,
        "step_id": "BDA-STEP-12",
        "master_guide_steps": ["S26", "S27", "S28"],
        "run_id": run_id,
        "source_id": source_id,
        "step11_artifact_id": step11_id,
        "config_id": config["config_id"],
        "claim_level": "independent_reconstruction",
        "input_audit": audit,
        "input_audit_sha256": _sha256(ROOT / "results/paper_reproduction" / run_id / "input_audit.json"),
        "population_labels": config["population_labels"],
        "balanced_data_status": "DIAGNOSTIC_ONLY_PENDING_VALIDITY_AUDIT",
        "balanced_mining_status": "BLOCKED_UNTIL_FULL_CATEGORICAL_VALIDITY_PASSES",
        "unresampled_baseline_status": "ORIGINAL_UNRESAMPLED_INDEPENDENT_RECONSTRUCTION",
        "pruning_status": "NOT_RUN; BDA-STEP-13",
        "full_threshold_grid_status": "NOT_RUN; BDA-STEP-13",
        "province_runs": existing.get("province_runs", {}),
        "aggregate_outputs": existing.get("aggregate_outputs", []),
    }
    _write_json(manifest_path, manifest)
    return manifest


def _record_province_outputs(manifest_path: Path, run_id: str, province: str,
                             result_root: Path, data_root: Path) -> None:
    manifest = _json(manifest_path)
    province_files = []
    for base in (result_root, ROOT / "artifacts/paper/itemsets" / run_id / province,
                 ROOT / "artifacts/paper/raw_rules" / run_id / province, data_root):
        if base.exists():
            for path in sorted(item for item in base.rglob("*") if item.is_file()):
                province_files.append({
                    "path": str(path.relative_to(ROOT)),
                    "size_bytes": path.stat().st_size,
                    "sha256": _sha256(path),
                })
    manifest.setdefault("province_runs", {})[province] = {
        "status": "COMPLETE",
        "summary_path": str((result_root / "province_run_summary.json").relative_to(ROOT)),
        "summary_sha256": _sha256(result_root / "province_run_summary.json"),
        "outputs": province_files,
    }
    run_root = ROOT / "results/paper_reproduction" / run_id
    completed = manifest["province_runs"]
    aggregate_files = []
    comparison_rows = []
    for done_province in PROVINCES:
        if done_province not in completed:
            continue
        comparison_path = run_root / done_province / "resampling_comparison.csv"
        with comparison_path.open(encoding="utf-8", newline="") as stream:
            comparison_rows.extend(csv.DictReader(stream))
    if set(PROVINCES).issubset(completed):
        for row in comparison_rows:
            row["count"] = int(row["count"])
        comparison_path = run_root / "published_comparison_all_provinces.csv"
        _write_csv(comparison_path, ["region", "source", "severity", "count"], comparison_rows)
        figure_path = ROOT / "visualizations/paper_reproduction" / run_id / "class_balance_table_iii_comparison.svg"
        _write_class_figure(figure_path, comparison_rows)
        aggregate_files.extend((comparison_path, figure_path))
        manifest["aggregate_outputs"] = [
            {"path": str(path.relative_to(ROOT)), "size_bytes": path.stat().st_size, "sha256": _sha256(path)}
            for path in aggregate_files
        ]
        manifest["province_runs_status"] = "ALL_THREE_PROVINCES_COMPLETE"
    else:
        manifest["province_runs_status"] = "PARTIAL"
    _write_json(manifest_path, manifest)


def run_audit_only() -> dict:
    config, targets, step11, step11_path, run_id, run_root = _load_context()
    run_root.mkdir(parents=True, exist_ok=True)
    audit = _audit_input(step11, run_root)
    manifest_path = ROOT / "artifacts/manifests" / f"paper_run_{run_id}.json"
    manifest = _update_combined_manifest(manifest_path, run_id, step11["source_id"], step11["artifact_id"], config, audit)
    return {"run_id": run_id, "audit_path": str(run_root / "input_audit.json"), "manifest": str(manifest_path), "eligible": audit["transaction_eligible_records"], "status": manifest["balanced_data_status"]}


def run_province(province: str, include_apriori: bool = True, include_rules: bool = True) -> dict:
    if province not in PROVINCES:
        raise PipelineError(f"Unknown province: {province}")
    config, targets, step11, step11_path, run_id, run_root = _load_context()
    audit_path = run_root / "input_audit.json"
    if not audit_path.is_file():
        raise PipelineError("Run --audit-only and validate the input audit before province execution")
    audit = _json(audit_path)
    counts = {(row["region"], row["y"]): row["count"] for row in audit["province_class_counts"]}
    expected_rows = sum(count for (region, _severity), count in counts.items() if region == province)
    if expected_rows <= 0:
        raise PipelineError(f"No eligible transactions found for {province}")
    mem_before = _mem_available_gib()
    process_rss_before = _proc_rss_mib()
    if mem_before < 3.0:
        raise PipelineError(f"R2 start gate requires >=3 GiB WSL MemAvailable; observed {mem_before:.3f} GiB")
    if process_rss_before > 2048:
        raise PipelineError(f"R2 process RSS exceeds 2 GiB start target: {process_rss_before:.1f} MiB")
    transaction_path = Path(step11["outputs"]["transactions"])
    vocabulary = _json(transaction_path / "vocabulary.json")
    feature_tokens = [entry["token"] for entry in vocabulary["features"]]
    feature_tokens = sorted(feature_tokens)
    factor_groups = _factor_groups(vocabulary, feature_tokens)
    frame = _get_province_frame(step11, province, expected_rows)
    feature_columns = [f"X_{token}" for token in feature_tokens]
    missing_columns = sorted(set(feature_columns) - set(frame.columns))
    if missing_columns:
        raise PipelineError(f"STEP-11 one-hot view is missing expected feature columns: {missing_columns[:5]}")
    X = frame[feature_columns].to_numpy(dtype=np.float64, copy=True)
    y = frame["y"].astype(str).to_numpy()
    row_ids = frame["source_row_id"].astype(str).to_numpy()
    event_ids = frame["source_event_id"].fillna("").astype(str).to_numpy()
    started = time.monotonic()
    sampler = run_smotetomek_diagnostic(
        X, y, feature_tokens, factor_groups, row_ids,
        random_state=config["smote_tomek"]["random_state"],
        k_neighbors=config["smote_tomek"]["k_neighbors"],
    )
    # Verify the exact configured composite on a small but structurally valid fixture
    # before accepting this province's staged diagnostic as protocol-conformant.
    parity_fixture = np.zeros((23, 6), dtype=np.float64)
    for row in range(23):
        parity_fixture[row, row % 2] = 1
        parity_fixture[row, 2 + ((row // 2) % 2)] = 1
        parity_fixture[row, 4 + (row % 2)] = 1
    parity_labels = np.asarray(["FATAL"] * 9 + ["MAJOR"] * 8 + ["MINOR"] * 6)
    parity = verify_staged_composite_parity(
        parity_fixture, parity_labels, random_state=config["smote_tomek"]["random_state"],
        k_neighbors=config["smote_tomek"]["k_neighbors"],
    )
    sampler.diagnostics["bounded_staged_composite_parity_fixture"] = parity
    table3 = targets["table_iii_post_smote_tomek_targets"][province]
    comparison_rows = []
    for source, source_counts in (("original_unresampled", sampler.diagnostics["original_class_counts"]),
                                  ("smote_tomek_diagnostic", sampler.diagnostics["cleaned_class_counts"]),
                                  ("paper_table_iii", table3)):
        for severity in ("FATAL", "MAJOR", "MINOR"):
            key = {"FATAL": "fatalities", "MAJOR": "serious_injuries", "MINOR": "minor_injuries"}[severity]
            comparison_rows.append({"region": province, "source": source, "severity": severity, "count": int(source_counts.get(severity, source_counts.get(key, 0)))})
    diagnostic_root = ROOT / "data/paper_balanced" / run_id / province
    npz_path = diagnostic_root / "smote_tomek_diagnostic_only.npz"
    lineage_path = diagnostic_root / "smote_tomek_retained_lineage.csv"
    _write_diagnostic_npz(npz_path, sampler, feature_tokens, row_ids, province)
    _write_lineage(lineage_path, sampler, row_ids, event_ids, run_id, province)
    result_root = run_root / province
    result_root.mkdir(parents=True, exist_ok=True)
    _write_json(result_root / "resampling_diagnostics.json", sampler.diagnostics)
    _write_csv(result_root / "resampling_comparison.csv", ["region", "source", "severity", "count"], comparison_rows)

    apriori_summary = None
    car_summaries = []
    if include_apriori:
        if not sampler.diagnostics["cleaned_validity"]["valid_for_categorical_mining"]:
            population_label = "ORIGINAL_UNRESAMPLED_INDEPENDENT_RECONSTRUCTION"
            original_matrix = pd.DataFrame(X.astype(bool, copy=False), columns=feature_tokens)
            for severity in ("FATAL", "MAJOR", "MINOR"):
                original_matrix[f"SEVERITY_{severity}"] = (y == severity)
            if not original_matrix[[f"SEVERITY_{c}" for c in ("FATAL", "MAJOR", "MINOR")]].sum(axis=1).eq(1).all():
                raise PipelineError("Original baseline does not contain exactly one severity item per row")
            min_support = config["apriori"]["minimum_support_for_step12"]
            apriori_result = run_apriori(original_matrix, min_support=min_support, max_len=None, low_memory=True)
            apriori_summary = apriori_result.summary | {
                "province": province,
                "population_label": population_label,
                "itemset_artifact_status": "COMPLETE_ORIGINAL_UNRESAMPLED_INDEPENDENT_RECONSTRUCTION",
                "smote_diagnostic_not_used": True,
            }
            itemset_dir = ROOT / "artifacts/paper/itemsets" / run_id / province
            itemset_path = itemset_dir / f"itemsets_min_support_{str(min_support).replace('.', '_')}.csv"
            _write_itemsets(itemset_path, apriori_result.itemsets, apriori_result.support_counts, len(original_matrix))
            _write_json(itemset_dir / "apriori_summary.json", apriori_summary)
            _write_json(result_root / "apriori_summary.json", apriori_summary)
            if include_rules:
                rules_dir = ROOT / "artifacts/paper/raw_rules" / run_id / province
                confidence = config["association_rule_generation"]["confidence_for_step12"]
                for family in ("compound_rhs", "severity_only_rhs"):
                    car_summaries.append(_write_rule_outputs(
                        rules_dir, family, apriori_result.support_counts,
                        len(original_matrix), confidence,
                    ))
            if apriori_result.summary["frequent_itemset_count"] == 0:
                apriori_summary["status"] = "COMPLETE_ZERO_ITEMSETS"
        else:
            apriori_summary = {
                "status": "BLOCKED_INVALID_SMOTE_OUTPUT",
                "population_label": "NO_SMOTE_INPUT_ACCEPTED",
                "frequent_itemset_count": 0,
                "reason": "Complete SMOTE-Tomek output passed categorical validity; original unresampled baseline was not substituted without need.",
            }
            _write_json(result_root / "apriori_summary.json", apriori_summary)

    result = {
        "province": province,
        "step11_artifact_id": step11["artifact_id"],
        "source_id": step11["source_id"],
        "original_transaction_rows": expected_rows,
        "original_class_counts": sampler.diagnostics["original_class_counts"],
        "sampler_release_status": sampler.diagnostics["release_status"],
        "cleaned_class_counts": sampler.diagnostics["cleaned_class_counts"],
        "apriori": apriori_summary,
        "car_summaries": car_summaries,
        "elapsed_seconds": round(time.monotonic() - started, 5),
        "python_max_rss_mib": round(_peak_rss_mib(), 3),
        "current_process_rss_mib": round(_proc_rss_mib(), 3),
        "wsl_mem_available_gib_before": mem_before,
        "wsl_mem_available_gib_after": _mem_available_gib(),
    }
    _write_json(result_root / "province_run_summary.json", result)
    manifest_path = ROOT / "artifacts/manifests" / f"paper_run_{run_id}.json"
    _record_province_outputs(manifest_path, run_id, province, result_root, diagnostic_root)
    return result


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--audit-only", action="store_true", help="validate/audit STEP-11 input without sampling")
    parser.add_argument("--province", choices=PROVINCES)
    parser.add_argument("--skip-apriori", action="store_true")
    parser.add_argument("--skip-rules", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.audit_only:
            result = run_audit_only()
        elif args.province:
            result = run_province(args.province, include_apriori=not args.skip_apriori, include_rules=not args.skip_rules)
        else:
            parser.error("Specify --audit-only or exactly one --province")
            return 2
    except (PipelineError, ManifestError, OSError, ValueError, MemoryError, ArithmeticError) as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
