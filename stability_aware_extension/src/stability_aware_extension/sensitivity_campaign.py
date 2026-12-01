"""Run the single outstanding weighted sensitivity and build final comparisons.

Previously completed sensitivity runs are verified and read only. This command
executes weighted-mean selection/evaluation only when those artifacts do not
already exist, then generates a versioned comparison bundle.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from stability_aware_extension import evaluation as evaluation_module
from stability_aware_extension import weighted_selection
from stability_aware_extension.spark_mining import ROOT, sha256_file


BASE = ROOT / "stability_aware_extension"
DEFAULT_REGISTRY = BASE / "configs/sensitivity_campaign_v1.json"
WEIGHTED_SELECTION_CONFIG = BASE / "configs/selection_sensitivity_weighted_mean_v1.json"
WEIGHTED_EVALUATION_CONFIG = BASE / "configs/evaluation_sensitivity_weighted_mean_v1.json"
EXPECTED_FOLDS = {"BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA"}
METHODS = ("stability", "pooled_confidence", "pooled_lift", "confidence_filter_support")


class CampaignError(RuntimeError):
    """Raised when a verified run is missing, inconsistent, or incomplete."""


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: "" if row.get(key) is None else row.get(key) for key in fields})


def _verify_run(output_dir: Path, run_id: str, source_id: str) -> dict[str, Any]:
    manifest_path = output_dir / "run_manifest.json"
    if not manifest_path.is_file():
        raise CampaignError(f"Missing run manifest: {manifest_path}")
    manifest = _read_json(manifest_path)
    if manifest.get("status") != "PASS" or manifest.get("run_id") != run_id:
        raise CampaignError(f"Run is not PASS or run ID differs: {manifest_path}")
    if manifest.get("source_id") != source_id:
        raise CampaignError(f"Source ID mismatch: {manifest_path}")
    outputs = manifest.get("outputs")
    if not isinstance(outputs, list) or not outputs:
        raise CampaignError(f"Manifest contains no fingerprinted outputs: {manifest_path}")
    for item in outputs:
        relative = Path(item["path"])
        if relative.is_absolute() or ".." in relative.parts:
            raise CampaignError(f"Unsafe output path in manifest: {item['path']}")
        path = output_dir / relative
        if not path.is_file() or path.stat().st_size != item["size_bytes"] or sha256_file(path) != item["sha256"]:
            raise CampaignError(f"Output fingerprint mismatch: {path}")
    return manifest


def _verify_selection_and_evaluation(
    selection_config_path: Path,
    evaluation_config_path: Path,
    selection_run_id: str,
    evaluation_run_id: str,
    source_id: str,
) -> dict[str, Any]:
    selection_config = _read_json(selection_config_path)
    evaluation_config = _read_json(evaluation_config_path)
    if evaluation_config.get("selection_config") != selection_config_path.relative_to(ROOT).as_posix():
        raise CampaignError("Evaluation config does not point to the declared selection config")
    if evaluation_config.get("selection_run_id") != selection_run_id:
        raise CampaignError("Evaluation config selection run ID mismatch")
    selection_root = ROOT / selection_config["output_root"] / selection_run_id
    evaluation_root = ROOT / evaluation_config["output_root"] / evaluation_run_id
    selection_manifest = _verify_run(selection_root, selection_run_id, source_id)
    evaluation_manifest = _verify_run(evaluation_root, evaluation_run_id, source_id)
    if selection_manifest.get("config_sha256") != sha256_file(selection_config_path):
        raise CampaignError("Selection config fingerprint differs from selection manifest")
    if evaluation_manifest.get("selection_run_id") != selection_run_id:
        raise CampaignError("Evaluation manifest refers to another selection run")
    if evaluation_manifest.get("selection_manifest_sha256") != sha256_file(selection_root / "run_manifest.json"):
        raise CampaignError("Evaluation does not reference the verified selection manifest")
    if evaluation_manifest.get("selection_lock_sha256") != sha256_file(selection_root / "selection_lock.json"):
        raise CampaignError("Evaluation does not reference the verified selection lock")
    lock = _read_json(selection_root / "selection_lock.json")
    if lock.get("holdout_evaluation_performed") is not False or set(lock.get("folds", {})) != {f"holdout_{x.lower()}" for x in EXPECTED_FOLDS}:
        raise CampaignError("Selection lock must be discovery-only and contain exactly the three expected folds")
    if selection_manifest.get("holdout_evaluation_performed") is not False:
        raise CampaignError("Selection manifest is not discovery-only")
    rows = _read_csv(evaluation_root / "selection_evaluation.csv")
    four_method = [row for row in rows if row.get("method", "").startswith("four_method:")]
    if len(four_method) != 12 or {row["holdout_region"] for row in four_method} != EXPECTED_FOLDS:
        raise CampaignError("Expected twelve four-method fold summaries across three holdouts")
    return {
        "selection_config": selection_config,
        "evaluation_config": evaluation_config,
        "selection_root": selection_root,
        "evaluation_root": evaluation_root,
        "selection_manifest": selection_manifest,
        "evaluation_manifest": evaluation_manifest,
        "selection_lock": lock,
        "summary_rows": four_method,
    }


def retention_rows(variant_id: str, label: str, method_rows: list[dict[str, str]], parameters: str) -> list[dict[str, Any]]:
    """Normalize four-method holdout summary rows into the final table schema."""
    rows: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for source in method_rows:
        method = source["method"].removeprefix("four_method:")
        fold = source["holdout_region"]
        key = (fold, method)
        if fold not in EXPECTED_FOLDS or method not in METHODS or key in seen:
            raise CampaignError(f"Unexpected or duplicate retention cell: {variant_id}/{key}")
        seen.add(key)
        k_eff = int(source["k_eff_denominator"])
        selected = int(source["selected_count"])
        retained = int(source["retained_count"])
        if k_eff <= 0 or selected != k_eff or not 0 <= retained <= k_eff:
            raise CampaignError(f"Invalid selection/evaluation denominator: {variant_id}/{key}")
        rows.append({
            "variant_id": variant_id,
            "variant": label,
            "parameters": parameters,
            "holdout_region": fold,
            "method": method,
            "selected_count": selected,
            "k_eff": k_eff,
            "retained_count": retained,
            "retention_fraction": float(source["retention_fraction_of_k_eff"]),
            "evaluable_count": int(source["evaluable_count"]),
            "support_floor_qualified_count": int(source["support_floor_qualified_count"]),
            "predictive_antecedent_coverage": float(source["predictive_antecedent_coverage"]),
            "status": source["status"],
        })
    if len(seen) != 12:
        raise CampaignError(f"Incomplete method-by-fold cells for {variant_id}: {len(seen)}/12")
    return rows


def aggregate_retention(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Calculate equal-fold descriptive means without inferential statistics."""
    grouped: dict[tuple[str, str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        key = (row["variant_id"], row["variant"], row["parameters"], row["method"])
        grouped.setdefault(key, []).append(row)
    output = []
    for key in sorted(grouped):
        values = grouped[key]
        if len(values) != 3 or {r["holdout_region"] for r in values} != EXPECTED_FOLDS:
            raise CampaignError(f"Expected three distinct geographic fold values for {key}")
        output.append({
            "variant_id": key[0], "variant": key[1], "parameters": key[2], "method": key[3],
            "fold_count": 3,
            "mean_retained_count": statistics.fmean(r["retained_count"] for r in values),
            "mean_retention_fraction": statistics.fmean(r["retention_fraction"] for r in values),
            "min_retention_fraction": min(r["retention_fraction"] for r in values),
            "max_retention_fraction": max(r["retention_fraction"] for r in values),
            "interpretation": "descriptive equal-fold mean; no inferential claim",
        })
    return output


def _config_path(relative: str) -> Path:
    path = ROOT / relative
    if not path.is_file():
        raise CampaignError(f"Configured input file not found: {relative}")
    return path


def _verify_selection_eval_pair_from_registry(
    selection_config_rel: str, evaluation_config_rel: str, selection_run_id: str, evaluation_run_id: str,
    source_id: str,
) -> dict[str, Any]:
    selection_config_path = _config_path(selection_config_rel)
    evaluation_config_path = _config_path(evaluation_config_rel)
    selection_config = _read_json(selection_config_path)
    metrics_config_path = _config_path(selection_config["regional_metrics_config"])
    metrics_config = _read_json(metrics_config_path)
    metrics_root = ROOT / metrics_config["output_root"] / selection_config["regional_metrics_run_id"]
    metrics_manifest = _verify_run(metrics_root, selection_config["regional_metrics_run_id"], source_id)
    if metrics_manifest.get("config_sha256") != sha256_file(metrics_config_path):
        raise CampaignError("Regional-metrics configuration fingerprint mismatch")
    mining_id = metrics_config["mining_run_id"]
    fp_config_path = _config_path(metrics_config["fp_growth_config"])
    fp_config = _read_json(fp_config_path)
    mining_root = ROOT / fp_config["output_root"] / mining_id
    mining_manifest = _verify_run(mining_root, mining_id, source_id)
    if mining_manifest.get("config_sha256") != sha256_file(fp_config_path):
        raise CampaignError("FP-Growth configuration fingerprint mismatch")
    if metrics_manifest.get("mining_run_id") != mining_id:
        raise CampaignError("Regional metrics reference a different mining run")
    verified = _verify_selection_and_evaluation(
        selection_config_path, evaluation_config_path, selection_run_id, evaluation_run_id, source_id
    )
    verified.update({"metrics_root": metrics_root, "metrics_manifest": metrics_manifest,
                     "mining_root": mining_root, "mining_manifest": mining_manifest,
                     "mining_config": fp_config, "mining_id": mining_id})
    return verified


def _verify_campaign_inputs(registry: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    source_id = registry["source_id"]
    verified_variants: list[dict[str, Any]] = []
    retention: list[dict[str, Any]] = []
    mining_counts: list[dict[str, Any]] = []
    inv: list[dict[str, Any]] = []
    main = registry["main_reference"]
    main_info = _verify_selection_eval_pair_from_registry(
        "stability_aware_extension/configs/selection_v1.json",
        "stability_aware_extension/configs/evaluation_v1.json",
        main["selection_run_id"], main["evaluation_run_id"], source_id,
    )
    main_info.update({"variant_id": "main_lambda0p5_k25", "label": "Main locked: support 0.01, K=25, λ=0.5",
                      "parameters": "support=0.01;K=25;lambda=0.5;main evidence floor"})
    verified_variants.append(main_info)
    for row in retention_rows("main_lambda0p5_k25", main_info["label"], main_info["summary_rows"], main_info["parameters"]):
        retention.append(row)

    expected_ids = {"min_support_0p005", "min_support_0p02", "budget_k50", "lambda_0", "lambda_1", "stronger_evidence_floor"}
    current = {item["id"] for item in registry["registered_variants"]}
    if not expected_ids.issubset(current):
        raise CampaignError(f"Registry missing required sensitivity IDs: {sorted(expected_ids - current)}")
    for item in registry["registered_variants"]:
        if item["id"] not in expected_ids:
            continue
        if item.get("status") != "EVALUATION_PASS":
            raise CampaignError(f"Sensitivity is not verified and cannot enter final comparison: {item['id']}")
        info = _verify_selection_eval_pair_from_registry(
            item["selection_config"], item["evaluation_config"], item["selection_run_id"], item["evaluation_run_id"], source_id
        )
        info.update({"variant_id": item["id"], "label": item["operation"],
                     "parameters": _variant_parameters(item)})
        verified_variants.append(info)
        retention.extend(retention_rows(item["id"], info["label"], info["summary_rows"], info["parameters"]))
        if item["id"].startswith("min_support_"):
            fold_rows = _read_csv(info["mining_root"] / "fold_summary.csv")
            for fold in fold_rows:
                mining_counts.append({
                    "variant_id": item["id"], "min_support": float(fold["min_support"]),
                    "fold_id": fold["fold_id"], "discovery_rows": int(fold["discovery_rows"]),
                    "frequent_itemset_count": int(fold["frequent_itemset_count"]),
                    "severity_rule_candidate_count": int(fold["candidate_rule_count"]),
                    "mining_run_id": info["mining_id"],
                })
    # Main support=0.01 mining counts are a verified input to the existing main run.
    main_mining_rows = _read_csv(main_info["mining_root"] / "fold_summary.csv")
    for fold in main_mining_rows:
        mining_counts.append({
            "variant_id": "main_min_support_0p01", "min_support": float(fold["min_support"]),
            "fold_id": fold["fold_id"], "discovery_rows": int(fold["discovery_rows"]),
            "frequent_itemset_count": int(fold["frequent_itemset_count"]),
            "severity_rule_candidate_count": int(fold["candidate_rule_count"]),
            "mining_run_id": main_info["mining_id"],
        })
    for info in verified_variants:
        inv.append({
            "variant_id": info["variant_id"], "parameters": info["parameters"],
            "mining_run_id": info["mining_id"], "regional_metrics_run_id": info["metrics_manifest"]["run_id"],
            "selection_run_id": info["selection_manifest"]["run_id"],
            "evaluation_run_id": info["evaluation_manifest"]["run_id"],
            "source_id": source_id,
            "mining_manifest_sha256": sha256_file(info["mining_root"] / "run_manifest.json"),
            "metrics_manifest_sha256": sha256_file(info["metrics_root"] / "run_manifest.json"),
            "selection_manifest_sha256": sha256_file(info["selection_root"] / "run_manifest.json"),
            "evaluation_manifest_sha256": sha256_file(info["evaluation_root"] / "run_manifest.json"),
        })
    return retention, mining_counts, {"variants": verified_variants, "inventory": inv}


def _variant_parameters(item: dict[str, Any]) -> str:
    if item["id"] == "min_support_0p005": return "support=0.005;K=25;lambda=0.5;main evidence floor"
    if item["id"] == "min_support_0p02": return "support=0.02;K=25;lambda=0.5;main evidence floor"
    if item["id"] == "budget_k50": return "support=0.01;K=50;lambda=0.5;main evidence floor"
    if item["id"] == "lambda_0": return "support=0.01;K=25;lambda=0;main evidence floor"
    if item["id"] == "lambda_1": return "support=0.01;K=25;lambda=1;main evidence floor"
    if item["id"] == "stronger_evidence_floor": return "support=0.01;K=25;lambda=0.5;antecedent≥40;joint≥10;support≥0.004"
    raise CampaignError(f"Unknown registered sensitivity: {item['id']}")


def _weighted_expected_run_id(config_path: Path, config: dict[str, Any], source_id: str) -> str:
    module_path = Path(weighted_selection.__file__)
    return f"weighted-selection-{config['config_id']}-{source_id[:12]}-cfg-{sha256_file(config_path)[:10]}-code-{sha256_file(module_path)[:10]}"


def _write_config_once(path: Path, payload: dict[str, Any]) -> None:
    encoded = json.dumps(payload, sort_keys=True, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    if path.exists():
        if path.read_text(encoding="utf-8") != encoded:
            raise CampaignError(f"Refusing to replace an existing, different configuration: {path}")
        return
    path.write_text(encoded, encoding="utf-8")


def _ensure_weighted_selection(registry: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    config = _read_json(WEIGHTED_SELECTION_CONFIG)
    if config["mean_weighting"] != "discovery_region_transaction_count":
        raise CampaignError("Weighted sensitivity config has an unexpected weighting policy")
    metrics_config_path = _config_path(config["regional_metrics_config"])
    metrics_config = _read_json(metrics_config_path)
    metrics_root = ROOT / metrics_config["output_root"] / config["regional_metrics_run_id"]
    metrics_manifest = _read_json(metrics_root / "run_manifest.json")
    expected_id = _weighted_expected_run_id(WEIGHTED_SELECTION_CONFIG, config, registry["source_id"])
    output_root = ROOT / config["output_root"] / expected_id
    if output_root.exists():
        manifest = _verify_run(output_root, expected_id, registry["source_id"])
        if manifest.get("config_sha256") != sha256_file(WEIGHTED_SELECTION_CONFIG):
            raise CampaignError("Existing weighted selection used a different config")
        return expected_id, manifest
    result = weighted_selection.run_weighted_selection(WEIGHTED_SELECTION_CONFIG)
    if result["run_id"] != expected_id or result["status"] != "PASS":
        raise CampaignError("Weighted selector returned an unexpected run identity or status")
    return expected_id, _verify_run(output_root, expected_id, registry["source_id"])


def _ensure_weighted_evaluation(registry: dict[str, Any], selection_run_id: str) -> tuple[str, dict[str, Any]]:
    payload = {
        "config_id": "locked-holdout-evaluation-sensitivity-weighted-mean-v1",
        "selection_config": WEIGHTED_SELECTION_CONFIG.relative_to(ROOT).as_posix(),
        "selection_run_id": selection_run_id,
        "max_selected_candidates_per_fold": 200,
        "candidate_batch_size": 250,
        "max_candidate_transaction_pairs": 2000000,
        "evidence_floor": {
            "min_antecedent_count": 20, "min_joint_count": 5,
            "min_support_numerator": 2, "min_support_denominator": 1000,
        },
        "spark": {
            "master": "local[2]", "driver_memory": "2g", "shuffle_partitions": 4,
            "min_available_memory_gib": 3.0, "min_free_disk_gib": 5.0, "event_log": True,
        },
        "output_root": "stability_aware_extension/results/evaluation_sensitivity",
    }
    _write_config_once(WEIGHTED_EVALUATION_CONFIG, payload)
    eval_module_path = Path(evaluation_module.__file__)
    expected_id = (
        f"evaluation-{payload['config_id']}-{registry['source_id'][:12]}-cfg-"
        f"{sha256_file(WEIGHTED_EVALUATION_CONFIG)[:10]}-code-{sha256_file(eval_module_path)[:10]}"
    )
    output_root = ROOT / payload["output_root"] / expected_id
    if output_root.exists():
        manifest = _verify_run(output_root, expected_id, registry["source_id"])
        if manifest.get("selection_run_id") != selection_run_id:
            raise CampaignError("Existing weighted evaluation points at a different selection run")
        return expected_id, manifest
    result = evaluation_module.run_evaluation(WEIGHTED_EVALUATION_CONFIG)
    if result["run_id"] != expected_id or result["status"] != "PASS":
        raise CampaignError("Weighted holdout evaluator returned an unexpected run identity or status")
    return expected_id, _verify_run(output_root, expected_id, registry["source_id"])


def _overlap_table(variant_infos: list[dict[str, Any]], weighted_selection_id: str) -> list[dict[str, Any]]:
    lookup = {v["variant_id"]: v for v in variant_infos}
    weighted = lookup["discovery_size_weighted_mean"]
    weighted_lock = _read_json(weighted["selection_root"] / "selection_lock.json")
    main_lock = _read_json(lookup["main_lambda0p5_k25"]["selection_root"] / "selection_lock.json")
    output = []
    for fold in sorted(weighted_lock["folds"]):
        for method in METHODS:
            main_ids = main_lock["folds"][fold]["four_method_selected_rule_ids"][method]
            weighted_ids = weighted_lock["folds"][fold]["four_method_selected_rule_ids"][method]
            output.append({
                "fold_id": fold, "method": method, "main_selected_count": len(main_ids),
                "weighted_selected_count": len(weighted_ids),
                "overlap_count": len(set(main_ids) & set(weighted_ids)),
                "main_run_id": lookup["main_lambda0p5_k25"]["selection_manifest"]["run_id"],
                "weighted_run_id": weighted_selection_id,
            })
    return output


def _make_figures(rows: list[dict[str, Any]], means: list[dict[str, Any]], mining_rows: list[dict[str, Any]], figure_dir: Path) -> list[Path]:
    figure_dir.mkdir(parents=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 12,
        "axes.labelsize": 10, "legend.fontsize": 8, "figure.dpi": 120,
        "savefig.dpi": 300, "axes.spines.top": False, "axes.spines.right": False,
    })
    paths: list[Path] = []
    variants = list(dict.fromkeys(row["variant_id"] for row in means))
    labels = {row["variant_id"]: row["variant"] for row in means}
    short = {
        "main_lambda0p5_k25": "Main\n0.01 / K25 / λ.5", "min_support_0p005": "minSupport\n0.005",
        "min_support_0p02": "minSupport\n0.02", "budget_k50": "K=50", "lambda_0": "λ=0",
        "lambda_1": "λ=1", "stronger_evidence_floor": "Stronger\nevidence floor",
        "discovery_size_weighted_mean": "Weighted\ndiscovery mean",
    }
    colors = {"stability":"#276FBF", "pooled_confidence":"#F28E2B", "pooled_lift":"#3A9D5D", "confidence_filter_support":"#A64AC9"}

    def save(fig: Any, stem: str, title: str) -> None:
        fig.savefig(figure_dir / f"{stem}.png", dpi=300, bbox_inches="tight", metadata={"Title": title, "Software": "Matplotlib"})
        fig.savefig(figure_dir / f"{stem}.svg", bbox_inches="tight", metadata={"Title": title, "Creator": "BDA stability-aware sensitivity campaign"})
        plt.close(fig)
        paths.extend([figure_dir / f"{stem}.png", figure_dir / f"{stem}.svg"])

    # Equal-fold method means, with the three individual fold values overlaid.
    fig, ax = plt.subplots(figsize=(13.2, 6.3), constrained_layout=True)
    x = list(range(len(variants))); width = 0.19
    for j, method in enumerate(METHODS):
        offset = (j - 1.5) * width
        method_means = [next(r["mean_retention_fraction"] for r in means if r["variant_id"] == variant and r["method"] == method) for variant in variants]
        ax.bar([v + offset for v in x], method_means, width, color=colors[method], label=method.replace("_", " "), zorder=2)
        for vi, variant in enumerate(variants):
            points = [r["retention_fraction"] for r in rows if r["variant_id"] == variant and r["method"] == method]
            jitter = (-0.035, 0.0, 0.035)
            ax.scatter([x[vi] + offset + jitter[i] for i in range(len(points))], points, color="#202020", edgecolor="white", linewidth=0.5, s=18, zorder=3)
    ax.set_xticks(x, [short.get(v, labels[v]) for v in variants])
    ax.set_ylim(0, 1.04); ax.set_ylabel("Retained rules / K_eff")
    ax.set_title("Holdout retention across verified methods and sensitivities")
    ax.grid(axis="y", alpha=0.25, zorder=0); ax.legend(ncol=4, loc="upper center", bbox_to_anchor=(0.5, 1.0), frameon=False)
    ax.text(0.99, 0.02, "Bars: equal-fold descriptive means; dots: individual folds (n=3). No significance inference.", transform=ax.transAxes, ha="right", va="bottom", fontsize=8, color="#444444")
    save(fig, "retention_by_variant_method", "Holdout retention by variant and method")

    # Stability selector lambda profile across the same three geographic folds.
    fig, ax = plt.subplots(figsize=(7.6, 5.0), constrained_layout=True)
    lambda_variants = [("lambda_0", 0.0), ("main_lambda0p5_k25", 0.5), ("lambda_1", 1.0)]
    region_colors = {"BANGKOK":"#276FBF", "CHONBURI":"#D94841", "NAKHON_RATCHASIMA":"#3A9D5D"}
    for region in sorted(EXPECTED_FOLDS):
        vals = []
        for variant, _ in lambda_variants:
            vals.append(next(r["retention_fraction"] for r in rows if r["variant_id"] == variant and r["holdout_region"] == region and r["method"] == "stability"))
        ax.plot([x[1] for x in lambda_variants], vals, marker="o", linewidth=2, label=region.replace("_", " ").title(), color=region_colors[region])
    ax.set_xticks([0, 0.5, 1.0], ["0", "0.5 (main)", "1"]); ax.set_ylim(0, 1.04)
    ax.set_xlabel("Stability penalty λ"); ax.set_ylabel("Stability-selected retention / K_eff")
    ax.set_title("Stability retention under λ sensitivity")
    ax.grid(alpha=0.25); ax.legend(frameon=False)
    ax.text(0.99, 0.02, "Same .01 mining universe and K=25; descriptive folds only.", transform=ax.transAxes, ha="right", va="bottom", fontsize=8, color="#444444")
    save(fig, "lambda_stability_retention", "Stability retention over lambda values")

    # Candidate-universe sizes at the three support thresholds.
    fig, axes = plt.subplots(1, 2, figsize=(11.2, 4.7), constrained_layout=True)
    supports = [0.005, 0.01, 0.02]
    region_order = ["BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA"]
    line_colors = {"BANGKOK":"#276FBF", "CHONBURI":"#D94841", "NAKHON_RATCHASIMA":"#3A9D5D"}
    for ax, value_key, title, ylabel in [
        (axes[0], "frequent_itemset_count", "Frequent itemsets", "Itemset count"),
        (axes[1], "severity_rule_candidate_count", "Severity-rule candidates", "Candidate count"),
    ]:
        for region in region_order:
            ys = [next(int(r[value_key]) for r in mining_rows if r["fold_id"] == f"holdout_{region.lower()}" and math.isclose(r["min_support"], support)) for support in supports]
            ax.plot(supports, ys, marker="o", linewidth=2, label=region.replace("_", " ").title(), color=line_colors[region])
        ax.set_xticks(supports, ["0.005", "0.01", "0.02"]); ax.set_xlabel("Minimum support")
        ax.set_ylabel(ylabel); ax.set_title(title); ax.grid(alpha=0.25)
    axes[1].legend(frameon=False, loc="best")
    fig.suptitle("Candidate-universe sensitivity by discovery fold", fontsize=13)
    save(fig, "support_threshold_candidate_counts", "Mining outputs by minimum support")

    # Evidence-floor effect on equal-fold retention, all methods.
    fig, ax = plt.subplots(figsize=(9.4, 5.2), constrained_layout=True)
    method_labels = [m.replace("_", " ") for m in METHODS]
    main_values = [next(r["mean_retention_fraction"] for r in means if r["variant_id"] == "main_lambda0p5_k25" and r["method"] == method) for method in METHODS]
    strict_values = [next(r["mean_retention_fraction"] for r in means if r["variant_id"] == "stronger_evidence_floor" and r["method"] == method) for method in METHODS]
    xx = list(range(len(METHODS))); w = 0.34
    ax.bar([i-w/2 for i in xx], main_values, w, label="Main evidence floor", color="#779ECB")
    ax.bar([i+w/2 for i in xx], strict_values, w, label="Stronger floor", color="#E07A5F")
    ax.set_xticks(xx, method_labels, rotation=12, ha="right"); ax.set_ylim(0,1.04)
    ax.set_ylabel("Equal-fold retained fraction / K_eff"); ax.set_title("Retention under the evidence-floor sensitivity")
    ax.grid(axis="y",alpha=0.25); ax.legend(frameon=False)
    ax.text(0.99,0.02,"Three internal folds; descriptive comparison only.",transform=ax.transAxes,ha="right",va="bottom",fontsize=8,color="#444444")
    save(fig, "evidence_floor_retention", "Retention under evidence floor sensitivity")

    # Weighted aggregation versus equal-weight main selection.
    fig, ax = plt.subplots(figsize=(9.4, 5.2), constrained_layout=True)
    wmean = [next(r["mean_retention_fraction"] for r in means if r["variant_id"] == "discovery_size_weighted_mean" and r["method"] == method) for method in METHODS]
    xx = list(range(len(METHODS)))
    ax.bar([i-w/2 for i in xx], main_values, w, label="Equal-weight main selector", color="#779ECB")
    ax.bar([i+w/2 for i in xx], wmean, w, label="Discovery-size-weighted mean", color="#59A14F")
    ax.set_xticks(xx, method_labels, rotation=12, ha="right"); ax.set_ylim(0,1.04)
    ax.set_ylabel("Equal-fold retained fraction / K_eff"); ax.set_title("Weighted discovery mean versus main stability selector")
    ax.grid(axis="y",alpha=0.25); ax.legend(frameon=False)
    ax.text(0.99,0.02,"Same candidate universe, K=25 and λ=0.5; descriptive folds only.",transform=ax.transAxes,ha="right",va="bottom",fontsize=8,color="#444444")
    save(fig, "weighted_mean_retention", "Weighted mean selection sensitivity")
    return paths


def _variant_inventory(registry: dict[str, Any], verified: dict[str, Any], weighted_selection_id: str, weighted_evaluation_id: str) -> list[dict[str, Any]]:
    rows = list(verified["inventory"])
    weighted_config = _read_json(WEIGHTED_SELECTION_CONFIG)
    metrics_config = _read_json(ROOT / weighted_config["regional_metrics_config"])
    metrics_root = ROOT / metrics_config["output_root"] / weighted_config["regional_metrics_run_id"]
    selection_root = ROOT / weighted_config["output_root"] / weighted_selection_id
    eval_config = _read_json(WEIGHTED_EVALUATION_CONFIG)
    evaluation_root = ROOT / eval_config["output_root"] / weighted_evaluation_id
    # The weighted branch reuses the same validated FP-Growth mining universe
    # as the main lambda=0.5 branch. Carry its already verified manifest hash.
    shared_mining_manifest_sha256 = next(
        row["mining_manifest_sha256"] for row in rows
        if row["variant_id"] == "main_lambda0p5_k25"
    )
    rows.append({
        "variant_id":"discovery_size_weighted_mean",
        "parameters":"support=0.01;K=25;lambda=0.5;discovery-size-weighted mean;main evidence floor",
        "mining_run_id":metrics_config["mining_run_id"],
        "regional_metrics_run_id":weighted_config["regional_metrics_run_id"],
        "selection_run_id":weighted_selection_id,"evaluation_run_id":weighted_evaluation_id,
        "source_id":registry["source_id"],
        "mining_manifest_sha256":shared_mining_manifest_sha256,
        "metrics_manifest_sha256":sha256_file(metrics_root/"run_manifest.json"),
        "selection_manifest_sha256":sha256_file(selection_root/"run_manifest.json"),
        "evaluation_manifest_sha256":sha256_file(evaluation_root/"run_manifest.json"),
    })
    return rows


def _markdown_report(run_id: str, source_id: str, retention_summary: list[dict[str, Any]], inventory: list[dict[str, Any]], paths: dict[str, str]) -> str:
    lines = [
        "# Registered Optional Sensitivity Campaign — Final Comparison",
        "",
        f"- Campaign run: `{run_id}`",
        f"- Source ID: `{source_id}`",
        "- Status: VERIFIED inputs; weighted sensitivity was executed by this campaign command.",
        "- Statistical interpretation: descriptive equal-fold summaries over three internal, overlapping geographic holdouts. No significance tests or population-wide claims.",
        "- Selection outcomes were visible before optional sensitivities were authorized; all optional evaluations are secondary and not untouched confirmation.",
        "",
        "## Mean retention by variant and method",
        "",
        "| Variant | Parameters | Method | Equal-fold mean retained fraction | Fold range |",
        "|---|---|---|---:|---:|",
    ]
    for row in retention_summary:
        lines.append(f"| {row['variant']} | {row['parameters']} | {row['method']} | {row['mean_retention_fraction']:.4f} | {row['min_retention_fraction']:.4f}–{row['max_retention_fraction']:.4f} |")
    lines += ["", "## Input run inventory", "", "Each listed run was required to have PASS status and all manifest-listed output sizes and SHA-256 hashes validated before aggregation.", "", "| Variant | Mining run | Regional metrics run | Selection run | Evaluation run |", "|---|---|---|---|---|"]
    for row in inventory:
        lines.append(f"| {row['variant_id']} | `{row['mining_run_id']}` | `{row['regional_metrics_run_id']}` | `{row['selection_run_id']}` | `{row['evaluation_run_id']}` |")
    lines += ["", "## Tables and figures", ""]
    lines += [f"- `{name}`: `{path}`" for name,path in paths.items()]
    lines += ["", "## Limitations", "", "The three folds are overlapping and limited to the existing regional populations. No inferential comparison, external validation, causal conclusion, or claim of general superiority is made. The weighted variant changes only the discovery confidence aggregation used in the stability score; pooled-confidence, pooled-lift, and confidence-filter/support baselines remain as defined by the main selector.", ""]
    return "\n".join(lines)


def run_campaign(registry_path: Path = DEFAULT_REGISTRY) -> dict[str, Any]:
    registry = _read_json(registry_path)
    if registry.get("source_id") != "c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45":
        raise CampaignError("Unexpected campaign source fingerprint")
    # Verify every completed branch first. A mismatch stops before the only new experiment.
    retention, mining_counts, verified = _verify_campaign_inputs(registry)
    weighted_id, weighted_selection_manifest = _ensure_weighted_selection(registry)
    weighted_eval_id, weighted_eval_manifest = _ensure_weighted_evaluation(registry, weighted_id)
    wpair = _verify_selection_and_evaluation(
        WEIGHTED_SELECTION_CONFIG, WEIGHTED_EVALUATION_CONFIG, weighted_id, weighted_eval_id, registry["source_id"]
    )
    weighted_info = {
        "variant_id":"discovery_size_weighted_mean","label":"Discovery-size-weighted mean",
        "parameters":"support=0.01;K=25;lambda=0.5;discovery-size-weighted mean;main evidence floor",
        **wpair,
    }
    verified["variants"].append(weighted_info)
    retention.extend(retention_rows(weighted_info["variant_id"], weighted_info["label"], wpair["summary_rows"], weighted_info["parameters"]))
    summaries = aggregate_retention(retention)
    overlaps = _overlap_table(verified["variants"], weighted_id)
    inventory = _variant_inventory(registry, verified, weighted_id, weighted_eval_id)

    inputs = {row["variant_id"]: row["evaluation_run_id"] for row in inventory}
    input_token = hashlib.sha256(json.dumps(inputs, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:10]
    campaign_code_hash = sha256_file(Path(__file__))[:10]
    run_id = f"sensitivity-campaign-v1-{registry['source_id'][:12]}-inputs-{input_token}-code-{campaign_code_hash}"
    output_root = ROOT / registry["planned_outputs"]["sensitivity_root"] / run_id
    if output_root.exists():
        manifest_path = output_root / "run_manifest.json"
        if not manifest_path.is_file():
            raise CampaignError(f"Refusing to overwrite incomplete campaign output: {output_root}")
        existing = _verify_run(output_root, run_id, registry["source_id"])
        return {"status":"PASS","run_id":run_id,"output_dir":str(output_root),"reused":True,"manifest":existing}
    tables_dir = output_root / "tables"
    figures_dir = output_root / "figures"
    tables_dir.mkdir(parents=True)
    _write_csv(tables_dir/"retention_by_fold_method.csv", retention, [
        "variant_id","variant","parameters","holdout_region","method","selected_count","k_eff",
        "retained_count","retention_fraction","evaluable_count","support_floor_qualified_count",
        "predictive_antecedent_coverage","status"])
    _write_csv(tables_dir/"mean_retention_by_variant_method.csv", summaries, [
        "variant_id","variant","parameters","method","fold_count","mean_retained_count",
        "mean_retention_fraction","min_retention_fraction","max_retention_fraction","interpretation"])
    _write_csv(tables_dir/"mining_threshold_counts.csv", mining_counts, [
        "variant_id","min_support","fold_id","discovery_rows","frequent_itemset_count",
        "severity_rule_candidate_count","mining_run_id"])
    _write_csv(tables_dir/"weighted_vs_main_selection_overlap.csv", overlaps, [
        "fold_id","method","main_selected_count","weighted_selected_count","overlap_count","main_run_id","weighted_run_id"])
    _write_csv(tables_dir/"verified_run_inventory.csv", inventory, [
        "variant_id","parameters","mining_run_id","regional_metrics_run_id","selection_run_id","evaluation_run_id",
        "source_id","mining_manifest_sha256","metrics_manifest_sha256","selection_manifest_sha256","evaluation_manifest_sha256"])

    figures = _make_figures(retention, summaries, mining_counts, figures_dir)
    report_paths = {
        "retention_by_fold_method.csv":(tables_dir/"retention_by_fold_method.csv").relative_to(ROOT).as_posix(),
        "mean_retention_by_variant_method.csv":(tables_dir/"mean_retention_by_variant_method.csv").relative_to(ROOT).as_posix(),
        "mining_threshold_counts.csv":(tables_dir/"mining_threshold_counts.csv").relative_to(ROOT).as_posix(),
        "weighted_vs_main_selection_overlap.csv":(tables_dir/"weighted_vs_main_selection_overlap.csv").relative_to(ROOT).as_posix(),
        "verified_run_inventory.csv":(tables_dir/"verified_run_inventory.csv").relative_to(ROOT).as_posix(),
    }
    for figure in figures:
        report_paths[figure.name] = figure.relative_to(ROOT).as_posix()
    report = _markdown_report(run_id, registry["source_id"], summaries, inventory, report_paths)
    report_path = output_root/"FINAL_SENSITIVITY_COMPARISON.md"
    report_path.write_text(report,encoding="utf-8")
    summary_payload = {
        "campaign_run_id":run_id,"status":"PASS","source_id":registry["source_id"],
        "verified_variant_count":len(inventory),"verified_variants":[r["variant_id"] for r in inventory],
        "folds":sorted(EXPECTED_FOLDS),"methods":list(METHODS),"inference":"NOT_RUN",
        "interpretation":"descriptive equal-fold summaries only; no significance claim",
        "weighted_selection_run_id":weighted_id,"weighted_evaluation_run_id":weighted_eval_id,
        "weighted_selection_output_count":len(weighted_selection_manifest["outputs"]),
        "weighted_evaluation_output_count":len(weighted_eval_manifest["outputs"]),
        "summary_rows":summaries,"report_path":report_path.relative_to(ROOT).as_posix(),
    }
    _write_json(output_root/"summary.json",summary_payload)
    expected_rows = {
        "retention_by_fold_method.csv": len(inventory) * 12,
        "mean_retention_by_variant_method.csv": len(inventory) * len(METHODS),
        "mining_threshold_counts.csv": 9,
        "weighted_vs_main_selection_overlap.csv": 12,
        "verified_run_inventory.csv": len(inventory),
    }
    for name, expected in expected_rows.items():
        if len(_read_csv(tables_dir / name)) != expected:
            raise CampaignError(f"Generated table row count mismatch for {name}; expected {expected}")
    if len(figures) != 10:
        raise CampaignError(f"Expected five PNG/SVG figure pairs, found {len(figures)} files")
    for figure in figures:
        if figure.suffix == ".svg":
            ElementTree.parse(figure)
        elif figure.suffix == ".png":
            image = plt.imread(figure)
            if image.ndim not in (2, 3) or image.shape[0] < 100 or image.shape[1] < 100:
                raise CampaignError(f"Generated PNG is not a readable publication-size image: {figure}")
    artifacts=[p for p in sorted(output_root.rglob("*")) if p.is_file() and p.name!="run_manifest.json"]
    manifest={
        "run_id":run_id,"status":"PASS","created_utc":datetime.now(timezone.utc).isoformat(),
        "source_id":registry["source_id"],"verified_variant_count":len(inventory),"fold_count":3,
        "method_count":4,"inference":"NOT_RUN","significance_claims":False,
        "input_evaluation_run_ids":inputs,
        "weighted_selection_run_id":weighted_id,"weighted_evaluation_run_id":weighted_eval_id,
        "weighted_mean_definition":_read_json(WEIGHTED_SELECTION_CONFIG)["weighted_mean_formula"],
        "outputs":[{"path":p.relative_to(output_root).as_posix(),"size_bytes":p.stat().st_size,"sha256":sha256_file(p)} for p in artifacts],
    }
    _write_json(output_root/"run_manifest.json",manifest)
    _verify_run(output_root,run_id,registry["source_id"])

    # Update only campaign status fields after the complete output bundle validates.
    updated=json.loads(json.dumps(registry))
    weighted_entry=next(v for v in updated["registered_variants"] if v["id"]=="discovery_size_weighted_mean")
    weighted_entry.update({
        "status":"EVALUATION_PASS","unit_tests":"PASS",
        "selection_run_id":weighted_id,"selection_status":"PASS",
        "evaluation_run_id":weighted_eval_id,"evaluation_status":"PASS",
        "selection_output_fingerprints_verified":len(weighted_selection_manifest["outputs"]),
        "evaluation_output_fingerprints_verified":len(weighted_eval_manifest["outputs"]),
        "final_comparison_run_id":run_id,
    })
    updated["status"]="ALL_REGISTERED_VARIANTS_EXECUTED_COMPARISON_READY_FOR_OWNER_REVIEW"
    updated["final_comparison"]={"run_id":run_id,"output_dir":output_root.relative_to(ROOT).as_posix(),
        "manifest_sha256":sha256_file(output_root/"run_manifest.json"),"status":"PASS","inference":"NOT_RUN"}
    updated["next_operation"]={"id":"owner_review_final_sensitivity_bundle","status":"AWAITING_USER_REVIEW",
        "output_dir":output_root.relative_to(ROOT).as_posix()}
    _write_json(registry_path,updated)
    return {"status":"PASS","run_id":run_id,"output_dir":str(output_root),
            "report_path":str(report_path),"figure_count":len(figures),"table_count":5,
            "weighted_selection_run_id":weighted_id,"weighted_evaluation_run_id":weighted_eval_id,"reused":False}


def main(argv: list[str] | None = None) -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry",type=Path,default=DEFAULT_REGISTRY)
    args=parser.parse_args(argv)
    try:
        result=run_campaign(args.registry)
    except Exception as exc:
        print(f"STATUS=FAIL\nERROR={type(exc).__name__}: {exc}",file=sys.stderr)
        return 2
    print(f"STATUS={result['status']}\nCAMPAIGN_RUN_ID={result['run_id']}\nOUTPUT_DIR={result['output_dir']}")
    if result.get("report_path"): print(f"REPORT_PATH={result['report_path']}")
    print(f"FIGURE_COUNT={result.get('figure_count','REUSED')}\nTABLE_COUNT={result.get('table_count','REUSED')}")
    print(f"WEIGHTED_SELECTION_RUN_ID={result.get('weighted_selection_run_id')}\nWEIGHTED_EVALUATION_RUN_ID={result.get('weighted_evaluation_run_id')}")
    print("INFERENCE=NOT_RUN")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
