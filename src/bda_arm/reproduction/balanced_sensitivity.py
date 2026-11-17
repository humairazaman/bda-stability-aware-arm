"""Validated RandomOverSampler mining sensitivities for BDA-STEP-14.

This module never edits the frozen STEP-11/12/13 artifacts or source CSVs. The
unambiguous M/D/Y parser recovery is an additional labeled population only.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import resource
import statistics
import time
from collections import Counter
from datetime import date, datetime
from fractions import Fraction
from pathlib import Path
from typing import Iterable, Mapping

import numpy as np
import pandas as pd
from imblearn.over_sampling import RandomOverSampler

from bda_arm.reproduction import grid
from bda_arm.reproduction.apriori import run_apriori
from bda_arm.reproduction.car_rules import iter_class_rules, passes_confidence
from bda_arm.reproduction.pipeline import _factor_groups
from bda_arm.reproduction.pruning import prune_rules


ROOT = Path(__file__).resolve().parents[3]
PROVINCES = grid.PROVINCES
CLASSES = ("FATAL", "MAJOR", "MINOR")
FACTORS = ("time", "road", "month", "vehicle", "location", "collision", "cause", "weather")
CONFIG_PATH = ROOT / "configs/balanced_sensitivity.yaml"
SOURCE_MANIFEST = ROOT / "artifacts/manifests/raw_sources.json"
STEP13_RUN_ID = "paper-grid-af4da722bc4d-7fae795de76c"
STEP13_MANIFEST = ROOT / "artifacts/manifests" / f"paper_grid_{STEP13_RUN_ID}.json"
STEP13_ROOT = ROOT / "results/paper_reproduction" / STEP13_RUN_ID
BRANCHES = {
    "FROZEN_GATE_BASELINE": "ORIGINAL_STEP11_ELIGIBILITY_PLUS_RANDOM_OVERSAMPLING",
    "UNAMBIGUOUS_MDY_RECOVERY": "STEP11_ELIGIBILITY_PLUS_UNAMBIGUOUS_MDY_MONTH_RECOVERY_PLUS_RANDOM_OVERSAMPLING",
}


class SensitivityError(RuntimeError):
    """Raised when inputs, source identity, validity, or resources fail a gate."""


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def _sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _write_csv(path: Path, rows: list[dict], fields: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fields is None:
        fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _mem_available_gib() -> float:
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:"):
            return int(line.split()[1]) / (1024 * 1024)
    raise SensitivityError("Cannot read WSL MemAvailable")


def _rss_mib() -> float:
    fields = Path("/proc/self/status").read_text().split("VmRSS:", 1)[1].splitlines()[0].split()
    return int(fields[0]) / 1024


def _peak_rss_mib() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def unambiguous_mdy_month(raw_value: object, source_year: int) -> int | None:
    """Parse M/D/YYYY only where D/M/YYYY is impossible and the date is valid."""
    if not isinstance(raw_value, str):
        return None
    parts = raw_value.split("/")
    if len(parts) != 3 or not all(part.isdigit() for part in parts):
        return None
    month, day, year = (int(part) for part in parts)
    if not (1 <= month <= 12 and 13 <= day <= 31 and year == source_year):
        return None
    try:
        parsed = date(year, month, day)
    except ValueError:
        return None
    # Requiring day > 12 ensures the D/M interpretation is impossible.
    return parsed.month


def validate_categorical_matrix(
    X: np.ndarray,
    y: Iterable[str],
    source_row_ids: Iterable[str],
    feature_tokens: list[str],
    factor_groups: Mapping[str, list[int]],
    *,
    require_unique_source_ids: bool = True,
) -> dict:
    """Validate a source or resampled matrix without coercing invalid values."""
    matrix = np.asarray(X)
    labels = np.asarray(list(y), dtype=str)
    ids = np.asarray(list(source_row_ids), dtype=str)
    if matrix.ndim != 2 or matrix.shape != (len(labels), len(feature_tokens)):
        raise SensitivityError("X, y, and feature-token dimensions do not agree")
    if len(ids) != len(labels) or matrix.shape[0] == 0:
        raise SensitivityError("A nonempty source-row ID is required for every row")
    if require_unique_source_ids and len(set(ids.tolist())) != len(ids):
        raise SensitivityError("Input source_row_id values must be unique")
    if not set(labels.tolist()) <= set(CLASSES):
        raise SensitivityError("Unexpected or missing severity class label")
    if not np.isfinite(matrix).all() or not np.isin(matrix, (0, 1, False, True)).all():
        raise SensitivityError("Categorical matrix must contain finite exact binary values")
    for factor, indices in factor_groups.items():
        if not indices:
            raise SensitivityError(f"Factor {factor} has no vocabulary dimensions")
        sums = matrix[:, np.asarray(indices, dtype=int)].sum(axis=1)
        if not np.isin(sums, (0, 1)).all():
            raise SensitivityError(f"Factor {factor} has an invalid category cardinality")
    return {
        "row_count": int(matrix.shape[0]),
        "feature_count": int(matrix.shape[1]),
        "binary": True,
        "class_labels_valid": True,
        "source_ids_unique": bool(len(set(ids.tolist())) == len(ids)),
        "factor_cardinality_valid": True,
        "class_counts": {label: int(np.count_nonzero(labels == label)) for label in CLASSES},
        "zero_active_factor_cells": {
            factor: int(np.count_nonzero(matrix[:, np.asarray(indices, dtype=int)].sum(axis=1) == 0))
            for factor, indices in factor_groups.items()
        },
    }


def balance_random_oversampler(
    X: np.ndarray,
    y: Iterable[str],
    source_row_ids: Iterable[str],
    *,
    random_state: int = 42,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, dict]:
    """Duplicate complete categorical rows; return deterministic sampled indices."""
    matrix = np.asarray(X)
    labels = np.asarray(list(y), dtype=str)
    ids = np.asarray(list(source_row_ids), dtype=str)
    if matrix.ndim != 2 or len(matrix) != len(labels) or len(ids) != len(labels):
        raise SensitivityError("RandomOverSampler inputs must align row for row")
    sampler = RandomOverSampler(sampling_strategy="auto", random_state=random_state)
    X_balanced, y_balanced = sampler.fit_resample(matrix, labels)
    indices = np.asarray(sampler.sample_indices_, dtype=np.int64)
    if len(indices) != len(y_balanced) or not np.array_equal(X_balanced, matrix[indices]):
        raise SensitivityError("RandomOverSampler output is not an exact resampling of source rows")
    if not np.array_equal(y_balanced, labels[indices]):
        raise SensitivityError("RandomOverSampler class labels do not follow sampled source rows")
    diagnostics = {
        "method": "RandomOverSampler",
        "sampling_strategy": "auto",
        "random_state": random_state,
        "original_class_counts": {label: int(np.count_nonzero(labels == label)) for label in CLASSES},
        "balanced_class_counts": {label: int(np.count_nonzero(y_balanced == label)) for label in CLASSES},
        "input_rows": int(len(labels)),
        "balanced_rows": int(len(y_balanced)),
        "duplicated_draws": int(len(indices) - len(labels)),
        "all_outputs_trace_to_source_rows": True,
    }
    return X_balanced, y_balanced, indices, diagnostics


def _load_inputs() -> tuple[dict, dict, dict, dict, dict]:
    step12, step11, paper_config, targets, evidence = grid._load_inputs()
    if not STEP13_MANIFEST.is_file():
        raise SensitivityError(f"Verified STEP-13 manifest missing: {STEP13_MANIFEST}")
    manifest = _read_json(STEP13_MANIFEST)
    if manifest.get("run_id") != STEP13_RUN_ID or manifest.get("province_runs_status") != "ALL_THREE_PROVINCES_COMPLETE":
        raise SensitivityError("STEP-13 baseline manifest is not the expected complete run")
    for item in manifest.get("aggregate_outputs", []) + manifest.get("primary_rule_outputs", []):
        path = ROOT / item["path"]
        if not path.is_file() or path.stat().st_size != item["size_bytes"] or _sha(path) != item["sha256"]:
            raise SensitivityError(f"STEP-13 output fingerprint mismatch: {path}")
    return step12, step11, paper_config, targets, evidence | {"step13_manifest": manifest}


def _run_id(evidence: dict) -> tuple[str, str, str]:
    digest = hashlib.sha256()
    paths = [
        ROOT / "src/bda_arm/reproduction/balanced_sensitivity.py",
        ROOT / "src/bda_arm/reproduction/pruning.py",
        ROOT / "src/bda_arm/reproduction/grid.py",
        ROOT / "src/bda_arm/reproduction/apriori.py",
        ROOT / "src/bda_arm/reproduction/car_rules.py",
        ROOT / "src/bda_arm/shared/metrics.py",
        CONFIG_PATH,
    ]
    for path in paths:
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
        digest.update(path.read_bytes())
    digest.update(evidence["step13_manifest"]["run_id"].encode())
    code_id = digest.hexdigest()
    run_id = f"balanced-sensitivity-{evidence['source_manifest']['source_id'][:16]}-{code_id[:12]}"
    return run_id, code_id, _sha(CONFIG_PATH)


def _read_province_inputs(step11: dict, province: str, feature_tokens: list[str], vocabulary: dict) -> dict[str, dict]:
    from pyspark.sql import SparkSession, functions as F

    feature_columns = [f"X_{token}" for token in feature_tokens]
    base = ROOT / step11["outputs"]["transactions"]
    spark = (SparkSession.builder.appName("bda-step14-balanced-sensitivity-input")
             .master("local[2]").config("spark.driver.memory", "1g")
             .config("spark.sql.shuffle.partitions", "2").config("spark.ui.enabled", "false").getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    try:
        onehot = spark.read.parquet(str(base / "onehot")).where(F.col("region") == province)
        baseline_pdf = onehot.select("source_year", "source_record_number", "source_row_id", "y", *feature_columns) \
            .orderBy("source_year", "source_record_number", "source_row_id").toPandas()
        baseline = {
            "X": baseline_pdf[feature_columns].to_numpy(dtype=np.uint8, copy=True),
            "y": baseline_pdf["y"].astype(str).to_numpy(),
            "source_row_ids": baseline_pdf["source_row_id"].astype(str).to_numpy(),
            "source_rows": int(len(baseline_pdf)),
        }
        cat_path = ROOT / step11["outputs"]["categorical"] / "records"
        fields = ["source_year", "source_record_number", "source_row_id", "region", "raw_month",
                  "month_parse_status", "time_parse_status", "severity_label", "category_road", "category_vehicle",
                  *[f"category_{factor}" for factor in FACTORS]]
        recovered_rows = (spark.read.parquet(str(cat_path)).where(
            (F.col("region") == province) & (F.col("month_parse_status") == "invalid_date")
        ).select(*fields).orderBy("source_year", "source_record_number", "source_row_id").collect())
    finally:
        spark.stop()

    token_index = {token: i for i, token in enumerate(feature_tokens)}
    vocabulary_map = {item["token"]: {"factor": item["factor"], "raw_value": item.get("raw_value")}
                      for item in vocabulary["features"]}
    recoverable: list[dict] = []
    date_status_counts: Counter[str] = Counter()
    extra_token_factors: dict[str, str] = {}
    for row in recovered_rows:
        record = row.asDict()
        date_status_counts["invalid_month_candidate_rows"] += 1
        year = int(record["source_year"])
        month = unambiguous_mdy_month(record["raw_month"], year)
        if month is None:
            date_status_counts["not_unambiguous_valid_mdy"] += 1
            continue
        date_status_counts["unambiguous_mdy"] += 1
        if record["severity_label"] not in CLASSES:
            date_status_counts["recovery_candidates_unclassified_severity"] += 1
        if record["time_parse_status"] not in {"valid", "missing"}:
            date_status_counts["recovery_candidates_invalid_time"] += 1
        if record["category_road"] is None:
            date_status_counts["recovery_candidates_missing_road"] += 1
        if record["category_vehicle"] is None:
            date_status_counts["recovery_candidates_missing_vehicle"] += 1
        if (record["severity_label"] not in CLASSES
                or record["time_parse_status"] not in {"valid", "missing"}
                or record["category_road"] is None or record["category_vehicle"] is None):
            date_status_counts["fails_remaining_frozen_gate"] += 1
            continue
        categories = {factor: record.get(f"category_{factor}") for factor in FACTORS}
        categories["month"] = str(month)
        for factor, token in categories.items():
            if token is None:
                continue
            if token not in token_index:
                # Recovery is a separate population. Preserve the upstream, deterministic
                # identity token and extend only this branch's vocabulary; baseline remains frozen.
                prior_factor = extra_token_factors.setdefault(token, factor)
                if prior_factor != factor:
                    raise SensitivityError(f"Identity token is assigned to multiple factors: {token}")
        recoverable.append({
            "categories": categories, "y": record["severity_label"], "source_row_id": record["source_row_id"],
            "source_year": year, "raw_month": record["raw_month"], "parsed_month": month,
            "source_record_number": record["source_record_number"],
        })
    recovery_tokens = sorted(set(feature_tokens) | set(extra_token_factors))
    recovery_vocabulary = dict(vocabulary_map)
    recovery_vocabulary.update({token: {"factor": factor, "raw_value": None,
                                        "vocabulary_origin": "recovered_source_record_identity_token"}
                                for token, factor in extra_token_factors.items()})
    recovery_index = {token: i for i, token in enumerate(recovery_tokens)}
    for item in recoverable:
        vector = np.zeros(len(recovery_tokens), dtype=np.uint8)
        for token in item.pop("categories").values():
            if token is not None:
                vector[recovery_index[token]] = 1
        item["X"] = vector
    expanded_baseline = np.zeros((len(baseline["X"]), len(recovery_tokens)), dtype=np.uint8)
    expanded_baseline[:, [recovery_index[token] for token in feature_tokens]] = baseline["X"]
    recovery_groups = _factor_groups_from_mapping(recovery_vocabulary, recovery_tokens)
    date_status_counts["added_to_recovery_population"] = len(recoverable)
    if len(set(baseline["source_row_ids"].tolist())) != len(baseline["source_row_ids"]):
        raise SensitivityError(f"Duplicate source IDs in frozen transaction frame for {province}")
    if set(baseline["source_row_ids"].tolist()) & {row["source_row_id"] for row in recoverable}:
        raise SensitivityError("Recovered invalid-month records overlap the frozen STEP-11 baseline")
    if recoverable:
        expanded = {
            "X": np.vstack([expanded_baseline, np.vstack([row["X"] for row in recoverable])]),
            "y": np.concatenate([baseline["y"], np.asarray([row["y"] for row in recoverable], dtype=str)]),
            "source_row_ids": np.concatenate([
                baseline["source_row_ids"], np.asarray([row["source_row_id"] for row in recoverable], dtype=str)
            ]),
        }
    else:
        expanded = {"X": expanded_baseline, "y": baseline["y"], "source_row_ids": baseline["source_row_ids"]}
    return {
        "FROZEN_GATE_BASELINE": baseline,
        "UNAMBIGUOUS_MDY_RECOVERY": expanded,
        "feature_tokens": {"FROZEN_GATE_BASELINE": feature_tokens, "UNAMBIGUOUS_MDY_RECOVERY": recovery_tokens},
        "vocabulary": {"FROZEN_GATE_BASELINE": vocabulary_map, "UNAMBIGUOUS_MDY_RECOVERY": recovery_vocabulary},
        "factor_groups": {"FROZEN_GATE_BASELINE": _factor_groups(vocabulary, feature_tokens),
                          "UNAMBIGUOUS_MDY_RECOVERY": recovery_groups},
        "recovered_lineage": recoverable,
        "month_audit": dict(date_status_counts),
    }


def _factor_applicability(X: np.ndarray, groups: dict[str, list[int]]) -> dict[str, int]:
    return {factor: int(np.count_nonzero(np.asarray(X)[:, indices].sum(axis=1) == 0)) for factor, indices in groups.items()}


def _factor_groups_from_mapping(vocabulary: Mapping[str, Mapping[str, str]], feature_tokens: list[str]) -> dict[str, list[int]]:
    lookup = {token: index for index, token in enumerate(feature_tokens)}
    groups: dict[str, list[int]] = {factor: [] for factor in FACTORS}
    for token, item in vocabulary.items():
        factor = item.get("factor")
        prefix_matches = token.split("_", 1)[0].lower() == factor
        if factor == "month" and token.isdigit():
            prefix_matches = 1 <= int(token) <= 12
        if (token not in lookup or item.get("factor") not in groups
                or not prefix_matches):
            raise SensitivityError(f"Invalid category vocabulary entry: {token}")
        groups[item["factor"]].append(lookup[token])
    return {factor: indices for factor, indices in groups.items() if indices}


def _validate_recovered_lineage(rows: list[dict], feature_tokens: list[str], groups: dict[str, list[int]]) -> dict:
    if not rows:
        return {"row_count": 0, "binary": True, "factor_cardinality_valid": True}
    X = np.vstack([row["X"] for row in rows])
    y = np.asarray([row["y"] for row in rows], dtype=str)
    ids = np.asarray([row["source_row_id"] for row in rows], dtype=str)
    return validate_categorical_matrix(X, y, ids, feature_tokens, groups)


def _serialize_rule(rule: Mapping) -> dict:
    output = dict(rule)
    for key, value in list(output.items()):
        if isinstance(value, Fraction):
            output[key] = float(value)
        elif isinstance(value, tuple):
            output[key] = "&".join(str(item) for item in value)
    return output


def _write_itemsets(path: Path, itemsets: list[tuple[str, ...]], counts: dict[tuple[str, ...], int], population: int) -> None:
    rows = [{"itemset": "&".join(items), "length": len(items), "count": counts[items],
             "support": counts[items] / population, "population_count": population}
            for items in itemsets]
    _write_csv(path, rows, ["itemset", "length", "count", "support", "population_count"])


def _make_transactions(X: np.ndarray, y: np.ndarray, feature_tokens: list[str]) -> pd.DataFrame:
    frame = pd.DataFrame(X.astype(bool, copy=False), columns=feature_tokens)
    for severity in CLASSES:
        frame[f"SEVERITY_{severity}"] = y == severity
    class_sums = frame[[f"SEVERITY_{c}" for c in CLASSES]].sum(axis=1)
    if not class_sums.eq(1).all():
        raise SensitivityError("Balanced transaction view must have exactly one severity item per row")
    if any(token.startswith("SEVERITY_") for token in feature_tokens):
        raise SensitivityError("Severity leaked into predictor X")
    return frame


def _balance_and_mine(
    branch: str, province: str, inputs: dict, feature_tokens: list[str], groups: dict[str, list[int]],
    vocabulary: dict, run_id: str, config: dict, targets: dict,
) -> dict:
    X = inputs["X"]
    y = inputs["y"]
    ids = inputs["source_row_ids"]
    input_validation = validate_categorical_matrix(X, y, ids, feature_tokens, groups)
    X_bal, y_bal, indices, balance = balance_random_oversampler(
        X, y, ids, random_state=config["random_state"]
    )
    output_ids = ids[indices]
    balanced_validation = validate_categorical_matrix(
        X_bal, y_bal, output_ids, feature_tokens, groups, require_unique_source_ids=False
    )
    # Repeat sampling in memory on the small province matrix to assert seed stability.
    X_check, y_check, idx_check, _ = balance_random_oversampler(X, y, ids, random_state=config["random_state"])
    deterministic = (np.array_equal(X_bal, X_check) and np.array_equal(y_bal, y_check)
                     and np.array_equal(indices, idx_check))
    if not deterministic:
        raise SensitivityError("RandomOverSampler output is not deterministic for the recorded seed")
    transactions = _make_transactions(X_bal, y_bal, feature_tokens)
    ros_root = ROOT / "data/paper_balanced" / run_id / branch / province
    itemset_root = ROOT / "artifacts/paper/balanced_sensitivity" / run_id / branch / province
    result_root = ROOT / "results/paper_reproduction/balanced_sensitivity" / run_id / branch / province
    for path in (ros_root, itemset_root, result_root):
        path.mkdir(parents=True, exist_ok=False)
    occurrence = Counter()
    occurrence_ids = []
    for source_id in output_ids:
        occurrence[source_id] += 1
        occurrence_ids.append(f"{source_id}#ros-copy-{occurrence[source_id]:04d}")
    npz_path = ros_root / "random_oversampled_transactions.npz"
    np.savez_compressed(
        npz_path, X=X_bal.astype(np.uint8, copy=False), y=y_bal.astype("U8"),
        sample_indices=indices, sampled_source_row_ids=output_ids.astype("U64"),
        balanced_row_ids=np.asarray(occurrence_ids, dtype="U80"), feature_tokens=np.asarray(feature_tokens, dtype="U128"),
    )
    lineage = [{"balanced_row_id": occurrence_ids[i], "sample_index": int(indices[i]),
                "source_row_id": str(output_ids[i]), "severity": str(y_bal[i]), "copy_number": occurrence[str(output_ids[i])]}
               for i in range(len(indices))]
    _write_csv(ros_root / "sampling_lineage.csv", lineage,
               ["balanced_row_id", "sample_index", "source_row_id", "severity", "copy_number"])
    transaction_fingerprint = _sha(npz_path)

    mining_started = time.monotonic()
    _assert_resource_budget(before_stage="Apriori", minimum_mem_gib=1.0, maximum_rss_mib=2048.0)
    apriori = run_apriori(transactions, min_support=float(config["min_support"]), max_len=None, low_memory=True)
    if _rss_mib() >= 2048 or _mem_available_gib() < 1.0:
        raise SensitivityError("Resource budget crossed after Apriori; do not begin CAR/grid stage")
    itemset_path = itemset_root / "frequent_itemsets_support_0_01.csv"
    _write_itemsets(itemset_path, apriori.itemsets, apriori.support_counts, len(transactions))
    _write_json(itemset_root / "apriori_summary.json", apriori.summary | {
        "branch": branch, "province": province, "population_kind": BRANCHES[branch],
        "transaction_sha256": transaction_fingerprint, "source_event_identity": "source-row provenance only; event identity remains unresolved",
    })

    candidates: dict[str, list[dict]] = {}
    car_summaries = {}
    for family in ("compound_rhs", "severity_only_rhs"):
        selected = []
        for rule in iter_class_rules(apriori.support_counts, len(transactions), family):
            if not passes_confidence(rule, float(config["confidence_grid"][0]), inclusive=True):
                continue
            lhs = rule["antecedent"]
            factor_signature = tuple(sorted({vocabulary[token]["factor"] for token in lhs}))
            selected.append({**rule, "antecedent": "&".join(rule["antecedent"]),
                             "consequent": "&".join(rule["consequent"]),
                             "union": "&".join(rule["union"]),
                             "token_factor": {k: v["factor"] for k, v in vocabulary.items()},
                             "factor_signature": factor_signature})
        candidates[family] = selected
        _write_csv(itemset_root / f"{family}_confidence_ge_0_4.csv",
                   [_serialize_rule(rule) for rule in selected])
        car_summaries[family] = {"rules_at_confidence_ge_0_4": len(selected),
                                 "lift_gt_1": sum(grid._lift_gt_one(rule) for rule in selected)}

    grid_counts: list[dict] = []
    severity_counts: list[dict] = []
    metric_stats: list[dict] = []
    primary_summary = None
    for variant in grid.SENSITIVITIES:
        family_rules = candidates[variant["family"]]
        for support in grid.SUPPORTS:
            for confidence in grid.CONFIDENCES:
                started = time.monotonic()
                raw = [rule for rule in family_rules if grid._passes_rule(rule, support, confidence, variant["strict_thresholds"])]
                lifted = raw if not variant["lift_filter"] else [rule for rule in raw if grid._lift_gt_one(rule)]
                pruned = prune_rules(lifted, strict_lift=variant["strict_lift"])
                counts, by_class, metrics = grid._cell_counts(
                    province, variant, support, confidence, raw, lifted, pruned,
                    time.monotonic() - started,
                )
                counts["branch"] = branch
                counts["population_kind"] = BRANCHES[branch]
                for row in by_class:
                    row["branch"] = branch
                    row["population_kind"] = BRANCHES[branch]
                for row in metrics:
                    row["branch"] = branch
                    row["population_kind"] = BRANCHES[branch]
                grid_counts.append(counts)
                severity_counts.extend(by_class)
                metric_stats.extend(metrics)
                if variant["variant"] == "primary_compound_f09" and support == "0.01" and confidence == "0.4":
                    primary_summary = counts
                if variant["materialize"]:
                    grid._cell_output(result_root.parent.parent, f"{branch}/{province}", support, confidence, lifted, pruned)
    if primary_summary is None:
        raise SensitivityError("Mainline default threshold cell was not produced")
    for filename, rows in (("threshold_grid_counts.csv", grid_counts),
                           ("threshold_grid_severity_counts.csv", severity_counts),
                           ("threshold_grid_metric_statistics.csv", metric_stats)):
        _write_csv(result_root / filename, rows)
    primary_pruned_path = result_root.parent.parent / "primary_pruned_rules" / branch / province / "support_0_01__confidence_0_4" / "pruned_rules.csv"
    with primary_pruned_path.open(encoding="utf-8", newline="") as stream:
        representatives = list(csv.DictReader(stream))[:30]
    _write_csv(result_root / "representative_rules.csv", representatives)
    summary = {
        "status": "COMPLETE", "branch": branch, "province": province,
        "population_kind": BRANCHES[branch], "source_rows": int(len(y)),
        "input_class_counts": input_validation["class_counts"],
        "balanced_class_counts": balance["balanced_class_counts"],
        "balanced_rows": balance["balanced_rows"], "duplicated_draws": balance["duplicated_draws"],
        "feature_count": len(feature_tokens), "transaction_item_count": transactions.shape[1],
        "input_validation": input_validation, "balanced_validation": balanced_validation,
        "sampling_reproducibility_exact": deterministic,
        "sampled_source_rows_all_from_input": balance["all_outputs_trace_to_source_rows"],
        "random_over_sampler": balance, "apriori": apriori.summary,
        "car_summaries": car_summaries, "mainline_default_cell": primary_summary,
        "grid_cell_count": len(grid_counts), "completed_grid_cells": sum(r["status"] == "COMPLETE" for r in grid_counts),
        "transaction_npz": npz_path.relative_to(ROOT).as_posix(),
        "transaction_npz_sha256": transaction_fingerprint,
        "elapsed_seconds_including_apriori_car_grid": round(time.monotonic() - mining_started, 6),
        "process_rss_mib_end": _rss_mib(), "python_peak_rss_mib": _peak_rss_mib(),
        "wsl_mem_available_gib_end": _mem_available_gib(),
    }
    _write_json(result_root / "province_summary.json", summary)
    return summary


def _assert_resource_budget(*, before_stage: str, minimum_mem_gib: float, maximum_rss_mib: float) -> None:
    mem, rss = _mem_available_gib(), _rss_mib()
    if mem < minimum_mem_gib or rss >= maximum_rss_mib:
        raise SensitivityError(
            f"Resource gate before {before_stage} failed: WSL MemAvailable={mem:.3f} GiB, RSS={rss:.1f} MiB"
        )


def _hash_tree(paths: Iterable[Path]) -> list[dict]:
    files = sorted({path.resolve() for root in paths if root.exists()
                    for path in ([root] if root.is_file() else root.rglob("*")) if path.is_file()})
    return [{"path": path.relative_to(ROOT).as_posix(), "size_bytes": path.stat().st_size, "sha256": _sha(path)}
            for path in files]


def _load_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _make_comparison_outputs(run_id: str, targets: dict, step13_manifest: dict) -> list[Path]:
    root = ROOT / "results/paper_reproduction/balanced_sensitivity" / run_id
    class_rows = []
    rule_rows = []
    table_iv_rows = []
    figure4_rows = []
    for branch in BRANCHES:
        for province in PROVINCES:
            summary = _read_json(root / branch / province / "province_summary.json")
            step13_counts = _load_csv(STEP13_ROOT / province / "grid_severity_counts.csv")
            local_counts = _load_csv(root / branch / province / "threshold_grid_severity_counts.csv")
            local_default = {(r["variant"], r["severity"]): r for r in local_counts
                             if r["support"] == "0.01" and r["confidence"] == "0.4"}
            baseline_default = {(r["variant"], r["severity"]): r for r in step13_counts
                                if r["support"] == "0.01" and r["confidence"] == "0.4"}
            published_class = targets["table_iii_post_smote_tomek_targets"][province]
            for severity in CLASSES:
                original_count = summary["input_class_counts"][severity]
                balanced_count = summary["balanced_class_counts"][severity]
                key_target = severity
                class_rows.append({
                    "branch": branch, "province": province, "severity": severity,
                    "source_event_count_before_ros": original_count,
                    "source_event_count_after_ros": balanced_count,
                    "published_table_iii_value_person_or_record_unit_unresolved": published_class[key_target],
                    "local_minus_paper_numeric_only": balanced_count - published_class[key_target],
                    "interpretation": "independent RandomOverSampler output; not paper SMOTE-Tomek; units/snapshot unresolved",
                })
                candidate = local_default[("primary_compound_f09", severity)]
                base = baseline_default[("primary_compound_f09", severity)]
                target = next(x for x in targets["table_iii_b_raw_pruned_results_targets"]
                              if x["province"] == province and x["severity"] == severity)
                rule_rows.append({
                    "branch": branch, "province": province, "severity": severity,
                    "source_rows": summary["source_rows"],
                    "ros_raw_after_support_confidence": candidate["raw_after_support_confidence"],
                    "ros_after_lift": candidate["after_lift_filter"],
                    "ros_after_F09": candidate["pruned_rule_count"],
                    "step13_unresampled_raw": base["raw_after_support_confidence"],
                    "step13_unresampled_after_lift": base["after_lift_filter"],
                    "step13_unresampled_after_F09": base["pruned_rule_count"],
                    "paper_raw_target": target["raw"], "paper_results_pruned_target": target["pruned_results"],
                    "paper_conclusion_bangkok_major_alternative": 342 if (province, severity) == ("BANGKOK", "MAJOR") else target["pruned_results"],
                    "claim_status": "NUMERICAL_COMPARISON_ONLY; ROS is not author SMOTE-Tomek",
                })
            for support in grid.SUPPORTS:
                for confidence in grid.CONFIDENCES:
                    for variant in ("primary_compound_f09", "V7_severity_only_rhs"):
                        local = next(r for r in local_counts if r["variant"] == variant and r["severity"] == "FATAL"
                                     and r["support"] == support and r["confidence"] == confidence)
                        if province == "CHONBURI":
                            table_iv = targets["table_iv_chonburi_fatal_attribute_counts"]["support_confidence"][support][confidence]
                            figure4 = targets["figure4_chonburi_fatal_rule_counts"]["support_confidence"][support][confidence]
                        else:
                            table_iv, figure4 = "", ""
                        table_iv_rows.append({"branch": branch, "province": province, "severity": "FATAL",
                            "variant": variant, "support": support, "confidence": confidence,
                            "local_raw_rules": local["raw_after_support_confidence"],
                            "local_pruned_rules": local["pruned_rule_count"],
                            "published_table_iv_target": table_iv,
                            "counting_unit": "UNRESOLVED_U16; candidate numeric comparison only"})
                        if province == "CHONBURI":
                            figure4_rows.append({"branch": branch, "variant": variant, "support": support,
                                "confidence": confidence, "local_raw_rules": local["raw_after_support_confidence"],
                                "local_pruned_rules": local["pruned_rule_count"],
                                "published_figure4_target": figure4,
                                "claim_status": "NUMERICAL_ONLY; ROS population and rule stage are independent"})

    outputs = []
    for name, rows in (("class_balance_comparison.csv", class_rows),
                       ("rule_count_comparison.csv", rule_rows),
                       ("table_iv_comparison.csv", table_iv_rows),
                       ("figure4_comparison.csv", figure4_rows)):
        path = root / name
        _write_csv(path, rows)
        outputs.append(path)
    examples = grid._read_published_examples()
    examples_path = root / "published_example_rules_comparison.csv"
    _write_csv(examples_path, examples)
    outputs.append(examples_path)
    aggregate = _load_csv(root / "rule_count_comparison.csv")
    _make_figures(run_id, class_rows, aggregate, figure4_rows)
    outputs.extend(sorted((ROOT / "visualizations/paper_reproduction/balanced_sensitivity" / run_id).glob("*.svg")))
    return outputs


def _plot_modules():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams["svg.hashsalt"] = "bda-step14-ros-sensitivity-v1"
    return plt


def _make_figures(run_id: str, class_rows: list[dict], rule_rows: list[dict], figure4_rows: list[dict]) -> None:
    plt = _plot_modules()
    out = ROOT / "visualizations/paper_reproduction/balanced_sensitivity" / run_id
    out.mkdir(parents=True, exist_ok=True)
    colors = {"FATAL": "#b9413e", "MAJOR": "#d4982a", "MINOR": "#4779a8"}
    fig, axes = plt.subplots(2, 3, figsize=(14, 7), constrained_layout=True)
    for ax, province in zip(axes.flat, PROVINCES * 2, strict=True):
        branch = "FROZEN_GATE_BASELINE" if ax in axes[0] else "UNAMBIGUOUS_MDY_RECOVERY"
        rows = [r for r in class_rows if r["province"] == province and r["branch"] == branch]
        positions = np.arange(3)
        before = [int(next(r["source_event_count_before_ros"] for r in rows if r["severity"] == sev)) for sev in CLASSES]
        after = [int(next(r["source_event_count_after_ros"] for r in rows if r["severity"] == sev)) for sev in CLASSES]
        ax.bar(positions - .18, before, .36, color=[colors[s] for s in CLASSES], alpha=.5, label="Before ROS")
        ax.bar(positions + .18, after, .36, color=[colors[s] for s in CLASSES], label="After ROS")
        ax.set_xticks(positions, CLASSES)
        ax.set_title(f"{province.replace('_',' ')} — {branch}")
        ax.set_ylabel("Transactions")
        ax.legend(fontsize=7)
    fig.suptitle("Class balance sensitivity: exact source-row duplication")
    fig.savefig(out / "class_balance_ros.svg", metadata={"Date": None, "Creator": "BDA-STEP-14"})
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5), constrained_layout=True)
    for ax, branch in zip(axes, BRANCHES, strict=True):
        rows = [r for r in rule_rows if r["branch"] == branch]
        x = np.arange(len(rows))
        ax.bar(x - .24, [int(r["step13_unresampled_raw"]) for r in rows], .24, label="STEP-13 raw")
        ax.bar(x, [int(r["ros_raw_after_support_confidence"]) for r in rows], .24, label="ROS raw")
        ax.bar(x + .24, [int(r["ros_after_F09"]) for r in rows], .24, label="ROS F09")
        ax.set_title(branch)
        ax.set_ylabel("Rule rows; support .01 / confidence .4")
        ax.set_xticks(x, [f"{r['province'].replace('_',' ')}\n{r['severity']}" for r in rows], fontsize=7)
        ax.legend(fontsize=8)
        ax.grid(axis="y", alpha=.2)
    fig.suptitle("Unresampled versus RandomOverSampler rule counts (numerical comparison)")
    fig.savefig(out / "rule_count_comparison.svg", metadata={"Date": None, "Creator": "BDA-STEP-14"})
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 6), constrained_layout=True)
    markers = {"FROZEN_GATE_BASELINE": "o", "UNAMBIGUOUS_MDY_RECOVERY": "^"}
    for branch in BRANCHES:
        points = []
        for province in PROVINCES:
            path = ROOT / "results/paper_reproduction/balanced_sensitivity" / run_id / "primary_pruned_rules" / branch / province / "support_0_01__confidence_0_4" / "pruned_rules.csv"
            with path.open(encoding="utf-8", newline="") as stream:
                points.extend(csv.DictReader(stream))
        ax.scatter([float(r["confidence"]) for r in points], [float(r["lift"]) for r in points],
                   s=7, alpha=.25, marker=markers[branch], label=f"{branch} ({len(points)} rules)")
    ax.axhline(1, color="black", linewidth=.8, linestyle="--")
    ax.set_xlabel("Confidence")
    ax.set_ylabel("Lift")
    ax.set_title("Primary F09 retained rules at support .01 / confidence .4")
    ax.legend(fontsize=7)
    ax.set_yscale("log")
    fig.savefig(out / "confidence_lift_ros_sensitivity.svg", metadata={"Date": None, "Creator": "BDA-STEP-14"})
    plt.close(fig)

    rows = [r for r in figure4_rows if r["branch"] == "FROZEN_GATE_BASELINE" and r["variant"] == "primary_compound_f09"]
    fig, ax = plt.subplots(figsize=(9, 5), constrained_layout=True)
    for support in grid.SUPPORTS:
        sub = sorted((r for r in rows if r["support"] == support), key=lambda r: float(r["confidence"]))
        ax.plot([float(r["confidence"]) for r in sub], [int(r["published_figure4_target"]) for r in sub],
                marker="o", label=f"Paper support {support}")
        ax.plot([float(r["confidence"]) for r in sub], [int(r["local_raw_rules"]) for r in sub],
                marker="x", linestyle="--", label=f"ROS local {support}")
    ax.set_xlabel("Minimum confidence")
    ax.set_ylabel("FATAL rule rows")
    ax.set_title("Figure 4 target versus categorical ROS baseline (not author SMOTE)")
    ax.legend(ncol=2, fontsize=7)
    ax.grid(alpha=.2)
    fig.savefig(out / "figure4_ros_numeric_comparison.svg", metadata={"Date": None, "Creator": "BDA-STEP-14"})
    plt.close(fig)


def _manifest_paths(run_id: str) -> list[Path]:
    return [ROOT / "data/paper_balanced" / run_id,
            ROOT / "artifacts/paper/balanced_sensitivity" / run_id,
            ROOT / "results/paper_reproduction/balanced_sensitivity" / run_id,
            ROOT / "visualizations/paper_reproduction/balanced_sensitivity" / run_id]


def run_province(province: str) -> dict:
    if province not in PROVINCES:
        raise SensitivityError(f"Unknown province: {province}")
    province_started = time.monotonic()
    mem_start = _mem_available_gib()
    rss_start = _rss_mib()
    _assert_resource_budget(before_stage="province load", minimum_mem_gib=3.0, maximum_rss_mib=2048.0)
    step12, step11, paper_config, targets, evidence = _load_inputs()
    config = _read_json(CONFIG_PATH)
    run_id, code_id, config_sha = _run_id(evidence)
    manifest_path = ROOT / "artifacts/manifests" / f"balanced_sensitivity_{run_id}.json"
    if manifest_path.is_file():
        manifest = _read_json(manifest_path)
        if province in manifest.get("province_status", {}):
            raise SensitivityError(f"Refusing to overwrite existing province result: {province}")
    else:
        manifest = {
            "manifest_version": 1, "operational_step": "BDA-STEP-14",
            "master_guide_coverage": ["S26 diagnostic audit", "S27", "S28", "S29", "S30", "S31 sensitivity comparison"],
            "master_guide_S32_status": "NOT_COMPLETED; S32 requires a separate related-work review",
            "run_id": run_id, "code_sha256": code_id, "config_sha256": config_sha,
            "source_id": evidence["source_manifest"]["source_id"],
            "step11_artifact_id": step11["artifact_id"], "step12_run_id": step12["run_id"],
            "step13_run_id": STEP13_RUN_ID, "claim_level": "independent_categorical_balancing_sensitivity",
            "balanced_branch": "RandomOverSampler; NOT author SMOTE-Tomek",
            "planned_branches": list(BRANCHES), "planned_grid_cells": 480,
            "completed_grid_cells": 0, "incomplete_grid_cells": 0,
            "input_hashes": {"raw_manifest_sha256": _sha(SOURCE_MANIFEST),
                             "step11_manifest_sha256": _sha(evidence["step11_manifest_path"]),
                             "step12_manifest_sha256": _sha(evidence["step12_manifest_path"]),
                             "step13_manifest_sha256": _sha(STEP13_MANIFEST),
                             "config_sha256": config_sha},
            "source_hashes": evidence["source_manifest"]["sources"],
            "province_status": {}, "output_hashes": [], "created_utc": datetime.now().astimezone().isoformat(),
        }
    run_root = ROOT / "results/paper_reproduction/balanced_sensitivity" / run_id
    run_root.mkdir(parents=True, exist_ok=True)
    transaction_root = ROOT / "data/transactions" / step11["artifact_id"]
    vocabulary_path = transaction_root / "vocabulary.json"
    vocabulary_record = _read_json(vocabulary_path)
    feature_tokens = sorted(item["token"] for item in vocabulary_record["features"])
    vocabulary = {item["token"]: {"factor": item["factor"], "raw_value": item.get("raw_value")}
                  for item in vocabulary_record["features"]}
    groups = _factor_groups(vocabulary_record, feature_tokens)
    branch_summaries = {}
    try:
        inputs = _read_province_inputs(step11, province, feature_tokens, vocabulary_record)
        for branch in BRANCHES:
            branch_summaries[branch] = _balance_and_mine(
                branch, province, inputs[branch], inputs["feature_tokens"][branch],
                inputs["factor_groups"][branch], inputs["vocabulary"][branch],
                run_id, config, targets,
            )
        month_audit = inputs["month_audit"]
        recovery_rows = inputs["recovered_lineage"]
        branch_summaries["UNAMBIGUOUS_MDY_RECOVERY"]["month_parse_audit"] = month_audit
        _write_csv(ROOT / "data/paper_balanced" / run_id / "UNAMBIGUOUS_MDY_RECOVERY" / province / "recovered_month_lineage.csv",
                   recovery_rows, ["source_row_id", "source_year", "raw_month", "parsed_month", "source_record_number", "y"])
        manifest["province_status"][province] = {"status": "COMPLETE", "branches": branch_summaries}
        manifest["province_status"][province]["resource"] = {
            "wsl_mem_available_gib_start": mem_start,
            "wsl_mem_available_gib_end": _mem_available_gib(),
            "python_rss_mib_start": rss_start,
            "python_peak_rss_mib": _peak_rss_mib(),
            "elapsed_seconds": round(time.monotonic() - province_started, 6),
        }
        manifest["completed_grid_cells"] = sum(
            item["completed_grid_cells"] for province_record in manifest["province_status"].values()
            for branch, item in province_record["branches"].items()
        )
        manifest["incomplete_grid_cells"] = manifest.get("incomplete_grid_cells", 0)
        manifest["run_status"] = "ALL_PROVINCES_COMPLETE" if set(manifest["province_status"]) == set(PROVINCES) else "PARTIAL"
        _write_json(manifest_path, manifest)
        if manifest["run_status"] == "ALL_PROVINCES_COMPLETE":
            _, _, _, targets_final, evidence_final = _load_inputs()
            comparison_paths = _make_comparison_outputs(run_id, targets_final, evidence_final["step13_manifest"])
            manifest["aggregate_outputs"] = [
                {"path": path.relative_to(ROOT).as_posix(), "size_bytes": path.stat().st_size, "sha256": _sha(path)}
                for path in comparison_paths
            ]
            manifest["output_hashes"] = _hash_tree(_manifest_paths(run_id))
            manifest["indexed_output_count"] = len(manifest["output_hashes"])
            manifest["all_outputs_hashed"] = True
            manifest["finalized_utc"] = datetime.now().astimezone().isoformat()
            _write_json(manifest_path, manifest)
        return {"province": province, "run_id": run_id, "status": manifest["province_status"][province]["status"],
                "branch_summaries": branch_summaries, "manifest": manifest_path.relative_to(ROOT).as_posix(),
                "wsl_mem_available_gib_start": mem_start, "wsl_mem_available_gib_end": _mem_available_gib(),
                "python_rss_mib_start": rss_start, "python_peak_rss_mib": _peak_rss_mib(),
                "elapsed_seconds": round(time.monotonic() - province_started, 6)}
    except Exception as exc:
        manifest["province_status"][province] = {"status": "FAILED_OR_INCOMPLETE", "error": f"{type(exc).__name__}: {exc}",
                                                 "completed_branches": branch_summaries}
        manifest["run_status"] = "INCOMPLETE"
        _write_json(manifest_path, manifest)
        raise


def finalize_existing_run(run_id: str) -> dict:
    """Finalize comparisons and fingerprints for already completed province runs."""
    manifest_path = ROOT / "artifacts/manifests" / f"balanced_sensitivity_{run_id}.json"
    if not manifest_path.is_file():
        raise SensitivityError(f"Cannot finalize missing run manifest: {manifest_path}")
    manifest = _read_json(manifest_path)
    if manifest.get("source_id") != _read_json(SOURCE_MANIFEST).get("source_id"):
        raise SensitivityError("Run source ID differs from the current raw source manifest")
    root = ROOT / "results/paper_reproduction/balanced_sensitivity" / run_id
    province_summaries: dict[str, dict] = {}
    for province in PROVINCES:
        branches = {}
        for branch in BRANCHES:
            summary_path = root / branch / province / "province_summary.json"
            if not summary_path.is_file():
                raise SensitivityError(f"Cannot finalize; missing completed branch summary: {summary_path}")
            summary = _read_json(summary_path)
            if summary.get("status") != "COMPLETE" or summary.get("completed_grid_cells") != 80:
                raise SensitivityError(f"Cannot finalize incomplete branch: {summary_path}")
            for required in ("threshold_grid_counts.csv", "threshold_grid_severity_counts.csv",
                             "threshold_grid_metric_statistics.csv", "representative_rules.csv"):
                if not (summary_path.parent / required).is_file():
                    raise SensitivityError(f"Cannot finalize; missing branch output: {summary_path.parent / required}")
            branches[branch] = summary
        province_summaries[province] = {"status": "COMPLETE", "branches": branches}
    if manifest.get("province_status", {}).get("CHONBURI", {}).get("status") == "FAILED_OR_INCOMPLETE":
        manifest["finalization_issue"] = {
            "initial_error": manifest["province_status"]["CHONBURI"].get("error"),
            "root_cause": "Comparison aggregation expected grid_severity_counts.csv; branch outputs are named threshold_grid_severity_counts.csv.",
            "resolution": "Corrected the comparison output path and verified all six branch summaries and all 480 threshold cells before finalizing.",
        }
    manifest["province_status"] = province_summaries
    manifest["completed_grid_cells"] = sum(
        summary["completed_grid_cells"] for province_record in province_summaries.values()
        for summary in province_record["branches"].values()
    )
    if manifest["completed_grid_cells"] != 480:
        raise SensitivityError(f"Expected 480 completed grid cells; found {manifest['completed_grid_cells']}")
    _, _, _, targets, evidence = _load_inputs()
    comparison_paths = _make_comparison_outputs(run_id, targets, evidence["step13_manifest"])
    recovery_audit = audit_recovery_populations()
    recovery_audit_path = root / "recovery_population_audit.json"
    _write_json(recovery_audit_path, recovery_audit)
    comparison_paths.append(recovery_audit_path)
    manifest["recovery_population_audit"] = recovery_audit
    manifest["aggregate_outputs"] = [
        {"path": path.relative_to(ROOT).as_posix(), "size_bytes": path.stat().st_size, "sha256": _sha(path)}
        for path in comparison_paths
    ]
    manifest["output_hashes"] = _hash_tree(_manifest_paths(run_id))
    manifest["indexed_output_count"] = len(manifest["output_hashes"])
    manifest["all_outputs_hashed"] = True
    manifest["run_status"] = "ALL_PROVINCES_COMPLETE"
    manifest["finalization_code_sha256"] = _sha(Path(__file__).resolve())
    manifest["finalized_utc"] = datetime.now().astimezone().isoformat()
    _write_json(manifest_path, manifest)
    return {"run_id": run_id, "run_status": manifest["run_status"],
            "completed_grid_cells": manifest["completed_grid_cells"],
            "indexed_output_count": manifest["indexed_output_count"],
            "manifest": manifest_path.relative_to(ROOT).as_posix()}


def audit_recovery_populations() -> dict:
    """Recompute regional counts for invalid-month records under unchanged gates."""
    _assert_resource_budget(before_stage="recovery audit", minimum_mem_gib=3.0, maximum_rss_mib=2048.0)
    _, step11, _, _, _ = _load_inputs()
    transaction_root = ROOT / "data/transactions" / step11["artifact_id"]
    vocabulary_record = _read_json(transaction_root / "vocabulary.json")
    feature_tokens = sorted(item["token"] for item in vocabulary_record["features"])
    report = {}
    for province in PROVINCES:
        inputs = _read_province_inputs(step11, province, feature_tokens, vocabulary_record)
        report[province] = inputs["month_audit"]
    return {"source_id": step11["source_id"], "province_audits": report,
            "total_invalid_month_candidates": sum(v.get("invalid_month_candidate_rows", 0) for v in report.values()),
            "total_added": sum(v.get("added_to_recovery_population", 0) for v in report.values()),
            "total_remaining_gate_failures": sum(v.get("fails_remaining_frozen_gate", 0) for v in report.values()),
            "ambiguous_dates_reinterpreted": 0}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--province", choices=PROVINCES)
    group.add_argument("--finalize-existing-run", metavar="RUN_ID")
    group.add_argument("--audit-recovery", action="store_true")
    args = parser.parse_args(argv)
    if args.province:
        result = run_province(args.province)
    elif args.finalize_existing_run:
        result = finalize_existing_run(args.finalize_existing_run)
    else:
        result = audit_recovery_populations()
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
