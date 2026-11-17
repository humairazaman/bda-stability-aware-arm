"""Sequential STEP-13 threshold-grid, pruning, and target comparison runner."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import resource
import statistics
import sys
import time
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from typing import Iterable, Mapping

from bda_arm.reproduction.pruning import PruningError, prune_rules
from bda_arm.shared.artifacts import load_manifest, verify_manifest_sources


ROOT = Path(__file__).resolve().parents[3]
PROVINCES = ("BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA")
CLASSES = ("FATAL", "MAJOR", "MINOR")
SUPPORTS = ("0.01", "0.02", "0.03", "0.04")
CONFIDENCES = ("0.4", "0.5", "0.6", "0.7")
STEP12_RUN_SUFFIX = "__af4da722bc4d"
STEP12_SOURCE_ID = "c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45"
STEP11_SUFFIX = "79e4fe83"
SENSITIVITIES = (
    {"variant": "primary_compound_f09", "family": "compound_rhs", "strict_thresholds": False, "lift_filter": True, "strict_lift": False, "materialize": True},
    {"variant": "V6_strict_thresholds", "family": "compound_rhs", "strict_thresholds": True, "lift_filter": True, "strict_lift": False, "materialize": False},
    {"variant": "V7_severity_only_rhs", "family": "severity_only_rhs", "strict_thresholds": False, "lift_filter": True, "strict_lift": False, "materialize": False},
    {"variant": "V8_no_lift_filter", "family": "compound_rhs", "strict_thresholds": False, "lift_filter": False, "strict_lift": False, "materialize": False},
    {"variant": "V9_strict_lift_pruning", "family": "compound_rhs", "strict_thresholds": False, "lift_filter": True, "strict_lift": True, "materialize": False},
)


class GridError(RuntimeError):
    """Raised when cached inputs, a grid cell, or an artifact fails validation."""


def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")


def _sha(path: Path) -> str:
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


def _rss_mib() -> float:
    for line in Path("/proc/self/status").read_text(encoding="ascii").splitlines():
        if line.startswith("VmRSS:"):
            return int(line.split()[1]) / 1024
    return float("nan")


def _peak_rss_mib() -> float:
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def _sha_indexed_files(entries: Iterable[Mapping]) -> int:
    checked = 0
    for entry in entries:
        path = ROOT / entry["path"]
        if not path.is_file() or path.stat().st_size != int(entry["size_bytes"]) or _sha(path) != entry["sha256"]:
            raise GridError(f"Input artifact fingerprint mismatch: {path}")
        checked += 1
    return checked


def _load_inputs() -> tuple[dict, dict, dict, Path, dict]:
    source_manifest_path = ROOT / "artifacts/manifests/raw_sources.json"
    source_manifest = load_manifest(source_manifest_path)
    verify_manifest_sources(source_manifest)
    step12_matches = sorted((ROOT / "artifacts/manifests").glob(f"paper_run_*{STEP12_RUN_SUFFIX}.json"))
    if len(step12_matches) != 1:
        raise GridError(f"Expected exactly one final STEP-12 manifest; found {len(step12_matches)}")
    step12_path = step12_matches[0]
    step12 = _json(step12_path)
    if step12.get("step_id") != "BDA-STEP-12" or step12.get("source_id") != STEP12_SOURCE_ID:
        raise GridError("STEP-12 manifest identity/source ID is not the verified expected input")
    if step12.get("province_runs_status") != "ALL_THREE_PROVINCES_COMPLETE":
        raise GridError("STEP-12 province runs are not all complete")
    checked = 0
    for province, entry in step12["province_runs"].items():
        if entry.get("status") != "COMPLETE":
            raise GridError(f"STEP-12 {province} run is not complete")
        checked += _sha_indexed_files(entry["outputs"])
    for entry in step12["aggregate_outputs"]:
        path = ROOT / entry["path"]
        if not path.is_file() or path.stat().st_size != int(entry["size_bytes"]) or _sha(path) != entry["sha256"]:
            raise GridError(f"STEP-12 aggregate output fingerprint mismatch: {path}")
        checked += 1
    input_audit_path = ROOT / "results/paper_reproduction" / step12["run_id"] / "input_audit.json"
    if not input_audit_path.is_file() or _sha(input_audit_path) != step12["input_audit_sha256"]:
        raise GridError("STEP-12 input audit fingerprint mismatch")
    if source_manifest["source_id"] != step12["source_id"]:
        raise GridError("Raw source manifest does not match STEP-12 source ID")
    step11_matches = sorted((ROOT / "artifacts/manifests").glob(f"paper_input_*{STEP11_SUFFIX}.json"))
    if len(step11_matches) != 1:
        raise GridError(f"Expected one corrected STEP-11 manifest; found {len(step11_matches)}")
    step11 = _json(step11_matches[0])
    if step11.get("artifact_id") != step12.get("step11_artifact_id"):
        raise GridError("STEP-11 artifact ID differs from STEP-12 manifest")
    for group, entries in step11["data_files"].items():
        base = ROOT / step11["outputs"][group]
        for entry in entries:
            path = base / entry["path"]
            if not path.is_file() or path.stat().st_size != int(entry["size_bytes"]) or _sha(path) != entry["sha256"]:
                raise GridError(f"STEP-11 {group} fingerprint mismatch: {path}")
            checked += 1
    for group, entries in (("results", step11["result_files"]), ("visualizations", step11["visualization_files"])):
        base = ROOT / step11["outputs"][group]
        for entry in entries:
            path = base / entry["path"]
            if not path.is_file() or path.stat().st_size != int(entry["size_bytes"]) or _sha(path) != entry["sha256"]:
                raise GridError(f"STEP-11 {group} fingerprint mismatch: {path}")
            checked += 1
    config_path = ROOT / "configs/paper_reproduction.yaml"
    config = _json(config_path)
    targets_path = ROOT / "experiments/paper_targets.yaml"
    targets = _json(targets_path)
    if config["source_id"] != step12["source_id"]:
        raise GridError("Current paper config source ID does not match STEP-12 input")
    code_paths = (ROOT / "src/bda_arm/reproduction/pruning.py", ROOT / "src/bda_arm/reproduction/grid.py")
    digest = hashlib.sha256()
    for path in code_paths:
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
        digest.update(path.read_bytes())
    for path in (config_path, targets_path, ROOT / "docs/PAPER_ANALYSIS.md"):
        digest.update(path.relative_to(ROOT).as_posix().encode() + b"\0")
        digest.update(path.read_bytes())
    step13_id = f"paper-grid-{step12['run_id'].split('__')[-1]}-{digest.hexdigest()[:12]}"
    return step12, step11, config, targets, {
        "step12_manifest_path": step12_path,
        "source_manifest_path": source_manifest_path,
        "step11_manifest_path": step11_matches[0],
        "input_files_verified": checked,
        "step13_run_id": step13_id,
        "code_and_reference_sha256": digest.hexdigest(),
        "config_sha256": _sha(config_path),
        "targets_sha256": _sha(targets_path),
        "paper_analysis_sha256": _sha(ROOT / "docs/PAPER_ANALYSIS.md"),
        "source_manifest": source_manifest,
    }


def _read_rule_csv(path: Path) -> list[dict]:
    rules = []
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        required = {"rule_id", "family", "antecedent", "consequent", "severity", "n_antecedent", "n_consequent", "n_joint", "population_count"}
        if not required.issubset(reader.fieldnames or []):
            raise GridError(f"Rule file lacks required columns: {path}")
        for row in reader:
            try:
                for field in ("n_antecedent", "n_consequent", "n_joint", "population_count"):
                    row[field] = int(row[field])
                row["support"] = Fraction(row["n_joint"], row["population_count"])
                row["confidence"] = Fraction(row["n_joint"], row["n_antecedent"])
                row["lift"] = Fraction(row["n_joint"] * row["population_count"], row["n_antecedent"] * row["n_consequent"])
            except (ValueError, ZeroDivisionError) as exc:
                raise GridError(f"Invalid exact metric counts in {path}: {exc}") from exc
            rules.append(row)
    if len({row["rule_id"] for row in rules}) != len(rules):
        raise GridError(f"Duplicate rule IDs found in cached Step-12 input: {path}")
    return rules


def _threshold_passes(numerator: int, denominator: int, threshold: str, strict: bool) -> bool:
    limit = Fraction(threshold)
    lhs = numerator * limit.denominator
    rhs = denominator * limit.numerator
    return lhs > rhs if strict else lhs >= rhs


def _passes_rule(rule: Mapping, support: str, confidence: str, strict: bool) -> bool:
    return (
        _threshold_passes(rule["n_joint"], rule["population_count"], support, strict)
        and _threshold_passes(rule["n_joint"], rule["n_antecedent"], confidence, strict)
    )


def _lift_gt_one(rule: Mapping) -> bool:
    return rule["n_joint"] * rule["population_count"] > rule["n_antecedent"] * rule["n_consequent"]


def _factor_signature(rule: Mapping, token_factor: Mapping[str, str]) -> tuple[str, ...]:
    try:
        lhs = rule["antecedent"]
        tokens = lhs.split("&") if isinstance(lhs, str) else tuple(lhs)
        factors = {token_factor[token] for token in tokens}
    except KeyError as exc:
        raise GridError(f"Rule antecedent token missing from STEP-11 vocabulary: {exc.args[0]}") from exc
    return tuple(sorted(factors))


def _rule_metrics(rule: Mapping) -> tuple[Fraction, Fraction, Fraction]:
    n_a, n_b, n_joint, total = (rule[k] for k in ("n_antecedent", "n_consequent", "n_joint", "population_count"))
    return Fraction(n_joint, total), Fraction(n_joint, n_a), Fraction(n_joint * total, n_a * n_b)


def _describe(rules: list[dict], scope: str, province: str, variant: str, family: str,
              support: str, confidence: str, token_factor: Mapping[str, str]) -> list[dict]:
    rows = []
    for severity in CLASSES:
        group = [rule for rule in rules if rule["severity"] == f"SEVERITY_{severity}"]
        antecedents = {
            tuple(rule["antecedent"].split("&")) if isinstance(rule["antecedent"], str) else tuple(rule["antecedent"])
            for rule in group
        }
        signatures = {_factor_signature(rule, token_factor) for rule in group}
        metric_values = [_rule_metrics(rule) for rule in group]
        metric_names = ("support", "confidence", "lift")
        metrics = {}
        for index, name in enumerate(metric_names):
            values = [value[index] for value in metric_values]
            metrics[f"{name}_mean"] = float(sum(values, Fraction()) / len(values)) if values else ""
            metrics[f"{name}_median"] = float(statistics.median(values)) if values else ""
            metrics[f"{name}_min"] = float(min(values)) if values else ""
            metrics[f"{name}_max"] = float(max(values)) if values else ""
        rows.append({
            "province": province, "variant": variant, "family": family,
            "minimum_support": support, "minimum_confidence": confidence,
            "severity": severity, "stage": scope, "rule_count": len(group),
            "distinct_antecedent_itemsets": len(antecedents),
            "distinct_antecedent_factor_signatures": len(signatures), **metrics,
        })
    return rows


def _csv_write(path: Path, fieldnames: list[str], rows: Iterable[Mapping]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _serialized_rule(rule: Mapping) -> dict:
    row = dict(rule)
    for name in ("support", "confidence", "lift"):
        value = row.get(name)
        if isinstance(value, Fraction):
            row[name] = float(value)
    for name in ("antecedent", "consequent"):
        if isinstance(row[name], tuple):
            row[name] = "&".join(row[name])
    return row


def _cell_output(root: Path, province: str, support: str, confidence: str,
                 lift_eligible: list[dict], pruning_result) -> None:
    cell = root / "primary_pruned_rules" / province / f"support_{support.replace('.', '_')}__confidence_{confidence.replace('.', '_')}"
    _csv_write(cell / "pruned_rules.csv", [
        "rule_id", "family", "antecedent", "consequent", "severity", "union",
        "n_antecedent", "n_consequent", "n_joint", "population_count", "support", "confidence", "lift",
    ], (_serialized_rule(row) for row in pruning_result.retained))
    trace_rows = []
    for row in pruning_result.trace:
        trace_rows.append({
            "rule_id": row["rule_id"], "antecedent": "&".join(row["antecedent"]),
            "consequent": "&".join(row["consequent"]), "status": row["status"],
            "reason": row["reason"], "dominating_rule_id": row["dominating_rule_id"],
        })
    _csv_write(cell / "pruning_trace.csv", ["rule_id", "antecedent", "consequent", "status", "reason", "dominating_rule_id"], trace_rows)


def _cell_counts(province: str, variant: dict, support: str, confidence: str,
                 raw: list[dict], lift_rules: list[dict], pruning_result,
                 elapsed: float, status: str = "COMPLETE", error: str = "") -> tuple[dict, list[dict], list[dict]]:
    summary = {
        "province": province, "variant": variant["variant"], "family": variant["family"],
        "support": support, "confidence": confidence,
        "support_boundary": "STRICT_GT" if variant["strict_thresholds"] else "INCLUSIVE_GE",
        "confidence_boundary": "STRICT_GT" if variant["strict_thresholds"] else "INCLUSIVE_GE",
        "lift_policy": "STRICT_GT_1" if variant["lift_filter"] else "NO_LIFT_FILTER",
        "pruning_policy": "F09_STRICT_LIFT" if variant["strict_lift"] else "F09_NONDECREASING_LIFT",
        "population_kind": "ORIGINAL_UNRESAMPLED_INDEPENDENT_RECONSTRUCTION",
        "candidate_source": "STEP12_COMPLETE_APRIORI_AND_PRELIFT_CAR_OUTPUTS; no recomputation",
        "status": status, "error": error,
        "raw_after_support_confidence": len(raw), "after_lift_filter": len(lift_rules),
        "unique_rule_sides_after_pruning": pruning_result.summary["unique_rule_sides"] if pruning_result else 0,
        "duplicate_side_rows_removed": pruning_result.summary["duplicate_side_rows"] if pruning_result else 0,
        "pruned_rule_count": len(pruning_result.retained) if pruning_result else 0,
        "dominated_rule_rows_removed": pruning_result.summary["pruned_dominated_rows"] if pruning_result else 0,
        "elapsed_seconds": round(elapsed, 6),
    }
    severity_rows = []
    metric_rows = []
    for severity in CLASSES:
        raw_class = [row for row in raw if row["severity"] == f"SEVERITY_{severity}"]
        lift_class = [row for row in lift_rules if row["severity"] == f"SEVERITY_{severity}"]
        pruned_class = [row for row in (pruning_result.retained if pruning_result else []) if row["severity"] == f"SEVERITY_{severity}"]
        raw_lhs = {tuple(row["antecedent"].split("&")) for row in raw_class}
        raw_signatures = {tuple(row["factor_signature"]) for row in raw_class}
        pruned_lhs = {
            tuple(row["antecedent"].split("&")) if isinstance(row["antecedent"], str) else tuple(row["antecedent"])
            for row in pruned_class
        }
        pruned_signatures = {tuple(row["factor_signature"]) for row in pruned_class}
        severity_rows.append({
            "province": province, "variant": variant["variant"], "family": variant["family"],
            "support": support, "confidence": confidence, "severity": severity,
            "status": status, "raw_after_support_confidence": len(raw_class),
            "after_lift_filter": len(lift_class), "pruned_rule_count": len(pruned_class),
            "distinct_lhs_raw": len(raw_lhs), "distinct_factor_signatures_raw": len(raw_signatures),
            "distinct_lhs_pruned": len(pruned_lhs), "distinct_factor_signatures_pruned": len(pruned_signatures),
        })
    for stage, stage_rules in (("raw_after_support_confidence", raw), ("after_lift_filter", lift_rules),
                               ("pruned", pruning_result.retained if pruning_result else [])):
        metric_rows.extend(_describe(stage_rules, stage, province, variant["variant"], variant["family"], support, confidence,
                                     {token: factor for row in stage_rules for token, factor in row["token_factor"].items()}))
    return summary, severity_rows, metric_rows


def _write_cell_status(row: dict, province: str, variant: dict, support: str, confidence: str, status: str, error: str = "") -> dict:
    return {
        "province": province, "variant": variant["variant"], "family": variant["family"],
        "support": support, "confidence": confidence,
        "support_boundary": "STRICT_GT" if variant["strict_thresholds"] else "INCLUSIVE_GE",
        "confidence_boundary": "STRICT_GT" if variant["strict_thresholds"] else "INCLUSIVE_GE",
        "lift_policy": "STRICT_GT_1" if variant["lift_filter"] else "NO_LIFT_FILTER",
        "pruning_policy": "F09_STRICT_LIFT" if variant["strict_lift"] else "F09_NONDECREASING_LIFT",
        "population_kind": "ORIGINAL_UNRESAMPLED_INDEPENDENT_RECONSTRUCTION",
        "status": status, "error": error,
        "raw_after_support_confidence": 0, "after_lift_filter": 0,
        "unique_rule_sides_after_pruning": 0, "duplicate_side_rows_removed": 0,
        "pruned_rule_count": 0, "dominated_rule_rows_removed": 0, "elapsed_seconds": 0.0,
    }


def _load_vocabulary(step11: dict) -> tuple[dict[str, str], Path]:
    vocab_path = ROOT / step11["outputs"]["transactions"] / "vocabulary.json"
    vocab = _json(vocab_path)
    mapping = {row["token"]: row["factor"] for row in vocab["features"]}
    if len(mapping) != len(vocab["features"]):
        raise GridError("STEP-11 vocabulary has duplicate tokens")
    return mapping, vocab_path


def _read_published_examples() -> list[dict]:
    path = ROOT / "docs/PAPER_ANALYSIS.md"
    found_table = False
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("### Tables V–VII"):
            found_table = True
            continue
        if found_table:
            if line.startswith("Table V is"):
                break
            fields = [part.strip() for part in line.strip().strip("|").split("|")]
            if len(fields) == 6 and fields[0].startswith(("V.", "VI.", "VII.")):
                rows.append({
                    "published_rule_id": fields[0], "antecedent": fields[1], "consequent": fields[2],
                    "support": fields[3], "confidence": fields[4], "lift": fields[5],
                    "source": "Visually verified BDA-STEP-05 ledger; PAPER_ANALYSIS.md",
                    "local_comparison_status": "NOT_COMPARABLE_NO_AUTHOR_TOKEN_CROSSWALK",
                    "local_rule_id": "", "local_support": "", "local_confidence": "", "local_lift": "",
                    "reason": "Published abbreviated category codes cannot be mapped completely to the local identity-hash/direct-map vocabulary without resolving U03/U06/U08. Blank local metrics mean unmatchable, not zero or absent pattern.",
                })
    if len(rows) != 30:
        raise GridError(f"Expected 30 visually verified example targets; parsed {len(rows)}")
    return rows


def _read_step12_rule_inputs(step12: dict, province: str) -> dict[str, list[dict]]:
    base = ROOT / "artifacts/paper/raw_rules" / step12["run_id"] / province
    return {
        family: _read_rule_csv(base / f"{family}_conf_0_4.csv")
        for family in ("compound_rhs", "severity_only_rhs")
    }


def _materialize_primary(root: Path, province: str, support: str, confidence: str,
                         lift_rules: list[dict], pruning_result) -> None:
    _cell_output(root, province, support, confidence, lift_rules, pruning_result)


def _update_manifest(manifest_path: Path, manifest: dict) -> None:
    _write_json(manifest_path, manifest)


def _hash_output_tree(path: Path) -> list[dict]:
    return [{"path": item.relative_to(ROOT).as_posix(), "size_bytes": item.stat().st_size, "sha256": _sha(item)}
            for item in sorted(item for item in path.rglob("*") if item.is_file())]


def run_province(province: str) -> dict:
    if province not in PROVINCES:
        raise GridError(f"Unknown province {province}")
    if _mem_available_gib() < 3.0:
        raise GridError(f"R2 province start requires >=3 GiB MemAvailable; observed {_mem_available_gib():.3f} GiB")
    step12, step11, config, targets, evidence = _load_inputs()
    run_id = evidence["step13_run_id"]
    result_root = ROOT / "results/paper_reproduction" / run_id
    province_root = result_root / province
    manifest_path = ROOT / "artifacts/manifests" / f"paper_grid_{run_id}.json"
    if province_root.exists():
        raise GridError(f"Refusing to overwrite an existing province output directory: {province_root}")
    if manifest_path.exists():
        manifest = _json(manifest_path)
        if province in manifest.get("province_runs", {}):
            raise GridError(f"Province already exists in run manifest; refusing overwrite: {province}")
    else:
        manifest = {
            "manifest_version": 1, "step_id": "BDA-STEP-13", "master_guide_steps": ["S29", "S30", "S31"],
            "run_id": run_id, "protocol_id": config["protocol_id"], "claim_level": "independent_reconstruction",
            "source_id": step12["source_id"], "step12_run_id": step12["run_id"],
            "step11_artifact_id": step12["step11_artifact_id"], "config_id": config["config_id"],
            "targets_path": "experiments/paper_targets.yaml", "inputs_verified": evidence["input_files_verified"],
            "input_hashes": {key: value for key, value in evidence.items() if key.endswith("_sha256")},
            "source_hashes": [{"path": item["relative_path"], "size_bytes": item["size_bytes"], "sha256": item["sha256"]} for item in evidence["source_manifest"]["sources"]],
            "planned_core_grid_cells": 48, "planned_total_cells_with_V6_V9": 240,
            "core_grid_definition": "3 provinces x 4 supports x 4 confidences; 16 cells/province",
            "variants": SENSITIVITIES,
            "balanced_smote_branch": "BLOCKED; STEP-12 synthetic output failed categorical validity and is excluded",
            "completed_cells": 0, "incomplete_cells": 0, "province_runs": {}, "aggregate_outputs": [],
            "created_utc": datetime.now(timezone.utc).isoformat(),
        }
    vocabulary, vocab_path = _load_vocabulary(step11)
    manifest["vocabulary_path"] = vocab_path.relative_to(ROOT).as_posix()
    manifest["vocabulary_sha256"] = _sha(vocab_path)
    candidates_by_family = _read_step12_rule_inputs(step12, province)
    for family, rules in candidates_by_family.items():
        population_values = {rule["population_count"] for rule in rules}
        if len(population_values) != 1 or next(iter(population_values)) != sum(
            row["count"] for row in step12["input_audit"]["province_class_counts"] if row["region"] == province
        ):
            raise GridError(f"Cached {family} population denominator is inconsistent for {province}")
        for rule in rules:
            rule["token_factor"] = vocabulary
            if any(token not in vocabulary for token in rule["antecedent"].split("&")):
                raise GridError(f"Rule references an unknown predictor token: {rule['rule_id']}")
            rule["factor_signature"] = _factor_signature(rule, vocabulary)
            if not (rule["n_joint"] <= min(rule["n_antecedent"], rule["n_consequent"]) <= rule["population_count"]):
                raise GridError(f"Invalid exact rule counts in cached STEP-12 rule {rule['rule_id']}")
    mem_start = _mem_available_gib()
    rss_start = _rss_mib()
    maxrss_start = _peak_rss_mib()
    started = time.monotonic()
    cell_rows: list[dict] = []
    severity_rows: list[dict] = []
    metric_rows: list[dict] = []
    statuses: dict[str, str] = {}
    stop_reason = ""
    for variant in SENSITIVITIES:
        family_rules = candidates_by_family[variant["family"]]
        for support in SUPPORTS:
            for confidence in CONFIDENCES:
                key = f"{variant['variant']}__{support}__{confidence}"
                if stop_reason:
                    status_row = _write_cell_status({}, province, variant, support, confidence, "INCOMPLETE_AFTER_STOP", stop_reason)
                    cell_rows.append(status_row)
                    statuses[key] = status_row["status"]
                    continue
                if _mem_available_gib() < 1.0 or _rss_mib() >= 3072:
                    stop_reason = f"R2 memory stop: MemAvailable={_mem_available_gib():.3f} GiB, process RSS={_rss_mib():.1f} MiB"
                    status_row = _write_cell_status({}, province, variant, support, confidence, "INCOMPLETE_RESOURCE_LIMIT", stop_reason)
                    cell_rows.append(status_row)
                    statuses[key] = status_row["status"]
                    continue
                cell_start = time.monotonic()
                try:
                    raw = [rule for rule in family_rules if _passes_rule(rule, support, confidence, variant["strict_thresholds"])]
                    lift_rules = raw if not variant["lift_filter"] else [rule for rule in raw if _lift_gt_one(rule)]
                    pruning_result = prune_rules(lift_rules, strict_lift=variant["strict_lift"])
                    summary, per_class, metrics = _cell_counts(
                        province, variant, support, confidence, raw, lift_rules, pruning_result,
                        time.monotonic() - cell_start,
                    )
                    cell_rows.append(summary)
                    severity_rows.extend(per_class)
                    metric_rows.extend(metrics)
                    statuses[key] = "COMPLETE"
                    if variant["materialize"]:
                        _materialize_primary(result_root, province, support, confidence, lift_rules, pruning_result)
                except (GridError, PruningError, ArithmeticError, ValueError, OSError) as exc:
                    stop_reason = f"Cell failed: {type(exc).__name__}: {exc}"
                    status_row = _write_cell_status({}, province, variant, support, confidence, "FAILED", stop_reason)
                    cell_rows.append(status_row)
                    statuses[key] = "FAILED"
    cells_path = province_root / "grid_counts.csv"
    severity_path = province_root / "grid_severity_counts.csv"
    metrics_path = province_root / "grid_metric_statistics.csv"
    _csv_write(cells_path, [
        "province", "variant", "family", "support", "confidence", "support_boundary", "confidence_boundary",
        "lift_policy", "pruning_policy", "population_kind", "candidate_source", "status", "error",
        "raw_after_support_confidence", "after_lift_filter", "unique_rule_sides_after_pruning",
        "duplicate_side_rows_removed", "pruned_rule_count", "dominated_rule_rows_removed", "elapsed_seconds",
    ], cell_rows)
    _csv_write(severity_path, [
        "province", "variant", "family", "support", "confidence", "severity", "status",
        "raw_after_support_confidence", "after_lift_filter", "pruned_rule_count", "distinct_lhs_raw",
        "distinct_factor_signatures_raw", "distinct_lhs_pruned", "distinct_factor_signatures_pruned",
    ], severity_rows)
    _csv_write(metrics_path, [
        "province", "variant", "family", "minimum_support", "minimum_confidence", "severity", "stage",
        "rule_count", "distinct_antecedent_itemsets", "distinct_antecedent_factor_signatures",
        "support_mean", "support_median", "support_min", "support_max", "confidence_mean", "confidence_median",
        "confidence_min", "confidence_max", "lift_mean", "lift_median", "lift_min", "lift_max",
    ], metric_rows)
    completed = sum(status == "COMPLETE" for status in statuses.values())
    incomplete = len(statuses) - completed
    run_summary = {
        "province": province, "run_id": run_id, "status": "COMPLETE" if incomplete == 0 else "INCOMPLETE",
        "planned_cells": len(SENSITIVITIES) * len(SUPPORTS) * len(CONFIDENCES),
        "completed_cells": completed, "incomplete_or_failed_cells": incomplete, "stop_reason": stop_reason,
        "eligible_source_record_count": sum(row["count"] for row in step12["input_audit"]["province_class_counts"] if row["region"] == province),
        "candidate_rule_rows": {family: len(rows) for family, rows in candidates_by_family.items()},
        "elapsed_seconds": round(time.monotonic() - started, 6),
        "wsl_mem_available_gib_start": mem_start, "wsl_mem_available_gib_end": _mem_available_gib(),
        "python_rss_mib_start": rss_start, "python_peak_rss_mib": _peak_rss_mib(),
        "python_peak_rss_mib_delta_from_process_start": max(0.0, _peak_rss_mib() - maxrss_start),
        "process_rss_mib_end": _rss_mib(), "spark_used": False,
    }
    _write_json(province_root / "run_summary.json", run_summary)
    manifest["province_runs"][province] = {
        "status": run_summary["status"], "completed_cells": completed, "incomplete_cells": incomplete,
        "summary": run_summary, "outputs": _hash_output_tree(province_root),
    }
    manifest["completed_cells"] = sum(item["completed_cells"] for item in manifest["province_runs"].values())
    manifest["incomplete_cells"] = sum(item["incomplete_cells"] for item in manifest["province_runs"].values())
    manifest["province_runs_status"] = "ALL_THREE_PROVINCES_COMPLETE" if all(
        manifest["province_runs"].get(region, {}).get("status") == "COMPLETE" for region in PROVINCES
    ) else ("INCOMPLETE" if any(item["status"] == "INCOMPLETE" for item in manifest["province_runs"].values()) else "PARTIAL")
    manifest["manifest_path"] = manifest_path.relative_to(ROOT).as_posix()
    _update_manifest(manifest_path, manifest)
    if manifest["province_runs_status"] == "ALL_THREE_PROVINCES_COMPLETE":
        _finalize_outputs(manifest_path, manifest, step12, step11, config, targets, evidence)
    return run_summary


def _finalize_outputs(manifest_path: Path, manifest: dict, step12: dict, step11: dict,
                      config: dict, targets: dict, evidence: dict) -> None:
    run_id = manifest["run_id"]
    root = ROOT / "results/paper_reproduction" / run_id
    all_counts: list[dict] = []
    all_severity: list[dict] = []
    all_metrics: list[dict] = []
    for province in PROVINCES:
        p = root / province
        for file_name, collector in (("grid_counts.csv", all_counts), ("grid_severity_counts.csv", all_severity),
                                     ("grid_metric_statistics.csv", all_metrics)):
            with (p / file_name).open(encoding="utf-8", newline="") as stream:
                collector.extend(csv.DictReader(stream))
    all_counts.sort(key=lambda r: (r["province"], r["variant"], float(r["support"]), float(r["confidence"])))
    all_severity.sort(key=lambda r: (r["province"], r["variant"], float(r["support"]), float(r["confidence"]), r["severity"]))
    out_counts, out_severity, out_metrics = root / "threshold_grid_counts.csv", root / "threshold_grid_severity_counts.csv", root / "threshold_grid_metric_statistics.csv"
    _csv_write(out_counts, list(all_counts[0]), all_counts)
    _csv_write(out_severity, list(all_severity[0]), all_severity)
    _csv_write(out_metrics, list(all_metrics[0]), all_metrics)
    by_sev = {(row["province"], row["variant"], row["support"], row["confidence"], row["severity"]): row for row in all_severity}
    published_counts = []
    for target in targets["table_iii_b_raw_pruned_results_targets"]:
        p, sev = target["province"], target["severity"]
        actual = by_sev[(p, "primary_compound_f09", "0.01", "0.4", sev)]
        published_counts.append({
            "province": p, "severity": sev, "support": "0.01", "confidence": "0.4",
            "paper_raw_target": target["raw"], "local_raw_after_support_confidence": int(actual["raw_after_support_confidence"]),
            "local_after_lift": int(actual["after_lift_filter"]), "local_pruned": int(actual["pruned_rule_count"]),
            "raw_signed_difference_local_minus_paper": int(actual["raw_after_support_confidence"]) - target["raw"],
            "paper_pruned_results_target": target["pruned_results"],
            "target_variant": "results_section_cell",
            "local_pruned_signed_difference_local_minus_results": int(actual["pruned_rule_count"]) - target["pruned_results"],
            "paper_conclusion_alternative_pruned_target": 342 if (p, sev) == ("BANGKOK", "MAJOR") else target["pruned_results"],
            "local_pruned_signed_difference_local_minus_conclusion_variant": int(actual["pruned_rule_count"]) - (342 if (p, sev) == ("BANGKOK", "MAJOR") else target["pruned_results"]),
            "claim_status": "NUMERICAL_ONLY_DIFFERENT_POPULATION_AND_METHOD; AUTHOR_EXACT_BLOCKED",
        })
    primary_rows = [r for r in published_counts]
    local_raw_total = sum(row["local_raw_after_support_confidence"] for row in primary_rows)
    local_lift_total = sum(row["local_after_lift"] for row in primary_rows)
    local_pruned_total = sum(row["local_pruned"] for row in primary_rows)
    for label, target in (("paper_results_cells_sum", 12531), ("paper_conclusion_variant_sum", 12532), ("master_guide_unsupported_aggregate", 12030)):
        published_counts.append({
            "province": "ALL_THREE", "severity": "ALL", "support": "0.01", "confidence": "0.4",
            "paper_raw_target": 16497, "local_raw_after_support_confidence": local_raw_total,
            "local_after_lift": local_lift_total, "local_pruned": local_pruned_total,
            "raw_signed_difference_local_minus_paper": local_raw_total - 16497,
            "paper_pruned_results_target": target,
            "local_pruned_signed_difference_local_minus_results": local_pruned_total - target,
            "paper_conclusion_alternative_pruned_target": target,
            "local_pruned_signed_difference_local_minus_conclusion_variant": local_pruned_total - target,
            "target_variant": label,
            "claim_status": "DERIVED_AGGREGATE_CONFLICT; NO_SINGLE_AUTHORITATIVE_TARGET; AUTHOR_EXACT_BLOCKED",
        })
    out_published = root / "published_rule_count_comparison.csv"
    _csv_write(out_published, list(published_counts[0]), published_counts)

    table_iv = []
    table_iv_targets = targets["table_iv_chonburi_fatal_attribute_counts"]["support_confidence"]
    for support in SUPPORTS:
        for confidence in CONFIDENCES:
            target_count = table_iv_targets[support][confidence]
            for variant in ("primary_compound_f09", "V7_severity_only_rhs"):
                row = by_sev[("CHONBURI", variant, support, confidence, "FATAL")]
                table_iv.append({
                    "province": "CHONBURI", "severity": "FATAL", "support": support, "confidence": confidence,
                    "published_table_iv_count": target_count,
                    "local_unique_lhs_raw": int(row["distinct_lhs_raw"]),
                    "local_unique_factor_signature_raw": int(row["distinct_factor_signatures_raw"]),
                    "local_raw_rule_count": int(row["raw_after_support_confidence"]),
                    "local_after_lift_rule_count": int(row["after_lift_filter"]),
                    "local_pruned_rule_count": int(row["pruned_rule_count"]),
                    "candidate_interpretations": "unique LHS sets and unique factor-signature sets are separately reported; caption says attributes, III.A says LHS combinations",
                    "counting_unit_status": "UNRESOLVED_U16",
                    "population_status": "ORIGINAL_UNRESAMPLED_INDEPENDENT_BASELINE; NOT AUTHOR_BALANCED_POPULATION",
                })
    out_table_iv = root / "table_iv_candidate_comparison.csv"
    _csv_write(out_table_iv, list(table_iv[0]), table_iv)

    figure4_rows = []
    figure_targets = targets["figure4_chonburi_fatal_rule_counts"]["support_confidence"]
    for support in SUPPORTS:
        for confidence in CONFIDENCES:
            paper_count = figure_targets[support][confidence]
            for variant in ("primary_compound_f09", "V7_severity_only_rhs"):
                row = by_sev[("CHONBURI", variant, support, confidence, "FATAL")]
                figure4_rows.append({
                    "province": "CHONBURI", "severity": "FATAL", "support": support, "confidence": confidence,
                    "variant": variant, "published_figure4_rule_count": paper_count,
                    "local_raw_before_lift": int(row["raw_after_support_confidence"]),
                    "local_after_lift": int(row["after_lift_filter"]), "local_after_pruning": int(row["pruned_rule_count"]),
                    "signed_diff_raw_local_minus_paper": int(row["raw_after_support_confidence"]) - paper_count,
                    "population_status": "ORIGINAL_UNRESAMPLED_INDEPENDENT_BASELINE; NOT AUTHOR_BALANCED_POPULATION",
                })
    out_figure4 = root / "figure4_published_comparison.csv"
    _csv_write(out_figure4, list(figure4_rows[0]), figure4_rows)
    examples = _read_published_examples()
    out_examples = root / "published_example_rules_comparison.csv"
    _csv_write(out_examples, list(examples[0]), examples)

    visual_root = ROOT / "visualizations/paper_reproduction" / run_id
    _make_grid_figure(visual_root / "threshold_grid_pruned_counts.svg", by_sev)
    _make_published_count_figure(visual_root / "published_rule_count_comparison.svg", published_counts[:9])
    _make_figure4_comparison(visual_root / "figure4_chonburi_comparison.svg", figure_targets, by_sev)
    aggregate_paths = [out_counts, out_severity, out_metrics, out_published, out_table_iv, out_figure4, out_examples,
                       visual_root / "threshold_grid_pruned_counts.svg", visual_root / "published_rule_count_comparison.svg",
                       visual_root / "figure4_chonburi_comparison.svg"]
    manifest["aggregate_outputs"] = [{
        "path": path.relative_to(ROOT).as_posix(), "size_bytes": path.stat().st_size, "sha256": _sha(path)
    } for path in aggregate_paths]
    primary_rule_root = root / "primary_pruned_rules"
    manifest["primary_rule_outputs"] = _hash_output_tree(primary_rule_root)
    if len(manifest["primary_rule_outputs"]) != 3 * len(SUPPORTS) * len(CONFIDENCES) * 2:
        raise GridError("Primary rule-output fingerprint index is incomplete")
    manifest["completed_core_grid_cells"] = sum(1 for row in all_counts if row["variant"] == "primary_compound_f09" and row["status"] == "COMPLETE")
    manifest["completed_sensitivity_grid_cells"] = len(all_counts) - manifest["completed_core_grid_cells"]
    manifest["published_example_rows"] = len(examples)
    manifest["published_example_matches"] = 0
    manifest["published_example_match_status"] = "NOT_COMPARABLE_NO_AUTHOR_TOKEN_CROSSWALK"
    manifest["published_counts_total_local_raw"] = local_raw_total
    manifest["published_counts_total_local_after_lift"] = local_lift_total
    manifest["published_counts_total_local_pruned"] = local_pruned_total
    manifest["finalized_utc"] = datetime.now(timezone.utc).isoformat()
    _update_manifest(manifest_path, manifest)


def _plot_modules():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    return plt


def _make_grid_figure(path: Path, by_sev: Mapping) -> None:
    plt = _plot_modules()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.8), constrained_layout=True)
    for ax, province in zip(axes, PROVINCES, strict=True):
        matrix = [[sum(int(by_sev[(province, "primary_compound_f09", s, c, severity)]["pruned_rule_count"])
                       for severity in ("FATAL", "MAJOR", "MINOR"))
                   for s in SUPPORTS] for c in CONFIDENCES]
        image = ax.imshow(matrix, aspect="auto", cmap="viridis")
        ax.set_title(province.replace("_", " "))
        ax.set_xticks(range(4), SUPPORTS)
        ax.set_yticks(range(4), CONFIDENCES)
        ax.set_xlabel("Minimum support")
        ax.set_ylabel("Minimum confidence")
        for yi, row in enumerate(matrix):
            for xi, value in enumerate(row):
                ax.text(xi, yi, str(value), ha="center", va="center",
                        color="white" if value < max(max(x) for x in matrix) * 0.58 else "black", fontsize=8)
    fig.colorbar(image, ax=axes, shrink=0.78, label="Retained rules after F09 pruning")
    fig.suptitle("Independent unresampled baseline: compound-RHS rules after lift and F09 pruning")
    fig.savefig(path, format="svg", metadata={"Date": None, "Creator": "BDA-STEP-13"})
    plt.close(fig)


def _make_published_count_figure(path: Path, rows: list[dict]) -> None:
    plt = _plot_modules()
    path.parent.mkdir(parents=True, exist_ok=True)
    labels = [f"{r['province'].title().replace('_', ' ')}\n{r['severity']}" for r in rows]
    x = list(range(len(rows)))
    width = 0.26
    fig, ax = plt.subplots(figsize=(13, 5.2), constrained_layout=True)
    ax.bar([i-width for i in x], [int(r["paper_raw_target"]) for r in rows], width, label="Paper raw count", color="#526f9d")
    ax.bar(x, [int(r["local_raw_after_support_confidence"]) for r in rows], width, label="Local raw before lift", color="#d89b3c")
    ax.bar([i+width for i in x], [int(r["local_pruned"]) for r in rows], width, label="Local pruned F09", color="#4d956b")
    ax.set_xticks(x, labels, fontsize=8)
    ax.set_ylabel("Rule count at support 0.01 / confidence 0.4")
    ax.set_title("Published and local counts (different data/method branches; numerical comparison only)")
    ax.legend()
    ax.grid(axis="y", alpha=0.2)
    fig.savefig(path, format="svg", metadata={"Date": None, "Creator": "BDA-STEP-13"})
    plt.close(fig)


def _make_figure4_comparison(path: Path, targets: dict, by_sev: Mapping) -> None:
    plt = _plot_modules()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True, sharey=False, constrained_layout=True)
    for ax, support in zip(axes.flat, SUPPORTS, strict=True):
        paper = [targets[support][confidence] for confidence in CONFIDENCES]
        for variant, stage, label, color in (
            ("primary_compound_f09", "raw_after_support_confidence", "Local raw", "#d89b3c"),
            ("primary_compound_f09", "after_lift_filter", "Local after lift", "#506fa4"),
            ("primary_compound_f09", "pruned_rule_count", "Local after prune", "#4d956b"),
        ):
            counts = [int(by_sev[("CHONBURI", variant, support, confidence, "FATAL")][stage]) for confidence in CONFIDENCES]
            ax.plot(CONFIDENCES, counts, marker="o", label=label, color=color)
        ax.plot(CONFIDENCES, paper, marker="s", linestyle="--", label="Published Figure 4", color="#a2485e")
        ax.set_title(f"Support {support}")
        ax.set_xlabel("Minimum confidence")
        ax.set_ylabel("FATAL-consequent rule count")
        ax.grid(alpha=0.25)
    axes.flat[0].legend(fontsize=7)
    fig.suptitle("Figure 4 comparison: local baseline and filtered stages are not paper-equivalent")
    fig.savefig(path, format="svg", metadata={"Date": None, "Creator": "BDA-STEP-13"})
    plt.close(fig)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--province", choices=PROVINCES, required=True,
                        help="Process exactly one province sequentially; invoke again for the next province")
    args = parser.parse_args(argv)
    try:
        result = run_province(args.province)
    except (GridError, PruningError, OSError, ValueError, ArithmeticError) as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if result["status"] == "COMPLETE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
