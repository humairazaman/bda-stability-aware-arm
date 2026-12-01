"""Discovery-size-weighted mean stability selector sensitivity.

This isolated selector reuses the validated S37 regional metric input and the
existing selection contracts. It leaves the main equal-weight selector and
all existing run artifacts unchanged.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from stability_aware_extension.selection import (
    SelectionError,
    _read_csv,
    _verify_metrics_run,
    _write_csv,
    _write_json,
    pool_rule,
    rank_and_select,
)
from stability_aware_extension.spark_mining import ROOT, sha256_file


class WeightedSelectionError(SelectionError):
    """Raised for invalid weighted-mean settings or regional inputs."""


def weighted_discovery_mean(confidences: list[float | None], regional_n: list[int]) -> float | None:
    """Return sum(n_region * confidence) / sum(n_region), or None if undefined."""
    if len(confidences) != len(regional_n) or len(confidences) < 2:
        raise WeightedSelectionError("Confidence and regional-size vectors must have equal length >= 2")
    if any(n <= 0 for n in regional_n):
        raise WeightedSelectionError("Discovery-region sizes must be positive")
    if any(value is not None and not math.isfinite(value) for value in confidences):
        raise WeightedSelectionError("Regional confidences must be finite or undefined")
    if any(value is None for value in confidences):
        return None
    denominator = sum(regional_n)
    if denominator <= 0:
        raise WeightedSelectionError("Total discovery population must be positive")
    return sum(n * float(value) for n, value in zip(regional_n, confidences)) / denominator


def apply_weighted_stability(candidate: dict[str, Any], penalty_lambda: float) -> dict[str, Any]:
    """Add the weighted mean and replace only the stability ranking score."""
    if penalty_lambda < 0 or not math.isfinite(penalty_lambda):
        raise WeightedSelectionError("stability penalty lambda must be finite and nonnegative")
    try:
        regional_n = [int(value) for value in json.loads(candidate["regional_n"])]
        confidences = json.loads(candidate["regional_confidence"])
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as exc:
        raise WeightedSelectionError("Candidate is missing valid regional_n/confidence arrays") from exc
    mean = weighted_discovery_mean(confidences, regional_n)
    score = None if mean is None else mean - penalty_lambda * float(candidate["confidence_range"])
    updated = dict(candidate)
    updated["weighted_mean_discovery_confidence"] = mean
    updated["stability_score"] = score
    updated["stability_score_variant"] = "discovery-size-weighted mean confidence minus lambda times confidence range"
    return updated


def run_weighted_selection(config_path: Path) -> dict[str, Any]:
    config = json.loads(config_path.read_text(encoding="utf-8"))
    required = ("regional_metrics_config", "regional_metrics_run_id", "target_k", "stability_penalty_lambda",
                "pooled_confidence_filter", "evidence_floor", "output_root", "mean_weighting", "weighted_mean_formula")
    missing = [key for key in required if key not in config]
    if missing:
        raise WeightedSelectionError(f"Missing configuration keys: {missing}")
    if config["mean_weighting"] != "discovery_region_transaction_count":
        raise WeightedSelectionError("Unsupported mean_weighting; expected discovery_region_transaction_count")
    if config["weighted_mean_formula"] != "sum(n_region * regional_confidence) / sum(n_region)":
        raise WeightedSelectionError("Unsupported weighted_mean_formula")

    metrics_config_path = ROOT / config["regional_metrics_config"]
    metrics_config = json.loads(metrics_config_path.read_text(encoding="utf-8"))
    metrics_root = ROOT / metrics_config["output_root"] / config["regional_metrics_run_id"]
    metrics_manifest_path = metrics_root / "run_manifest.json"
    metrics_manifest = json.loads(metrics_manifest_path.read_text(encoding="utf-8"))
    _verify_metrics_run(metrics_root, metrics_manifest, config)
    source_id = metrics_manifest["source_id"]
    artifact_id = metrics_manifest["step11_artifact_id"]

    grouped: dict[tuple[str, str], list[dict[str, str]]] = {}
    for row in _read_csv(metrics_root / "regional_metrics.csv"):
        if row["source_id"] != source_id or row["step11_artifact_id"] != artifact_id:
            raise WeightedSelectionError("Regional metric provenance differs from its manifest")
        grouped.setdefault((row["fold_id"], row["rule_id"]), []).append(row)
    if not grouped:
        raise WeightedSelectionError("Regional metrics contain no candidates")

    summaries: list[dict[str, Any]] = []
    all_audit: list[dict[str, Any]] = []
    locks: dict[str, Any] = {}
    for fold_id in sorted({key[0] for key in grouped}):
        fold_candidates = []
        for key in sorted(k for k in grouped if k[0] == fold_id):
            candidate = pool_rule(grouped[key], float(config["stability_penalty_lambda"]), config["evidence_floor"])
            candidate = apply_weighted_stability(candidate, float(config["stability_penalty_lambda"]))
            fold_candidates.append(candidate)
        _, selection = rank_and_select(fold_candidates, int(config["target_k"]), float(config["pooled_confidence_filter"]))
        if len({row["rule_id"] for row in fold_candidates}) != len(fold_candidates):
            raise WeightedSelectionError(f"Duplicate candidate IDs in {fold_id}")
        ranks = {method: {rule_id: i + 1 for i, rule_id in enumerate(ids)}
                 for method, ids in selection["ranked_rule_ids"].items()}
        for candidate in fold_candidates:
            audit = dict(candidate)
            for method in ("stability", "pooled_confidence", "pooled_lift", "confidence_filter_support"):
                audit[f"rank_{method}"] = ranks[method].get(candidate["rule_id"])
            all_audit.append(audit)
        selection_hash = hashlib.sha256(json.dumps(selection, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        locks[fold_id] = {
            "source_id": source_id,
            "step11_artifact_id": artifact_id,
            "regional_metrics_run_id": config["regional_metrics_run_id"],
            "summary": selection["summary"],
            "four_method_selected_rule_ids": selection["four_method_selected_rule_ids"],
            "three_ranker_selected_rule_ids": selection["three_ranker_selected_rule_ids"],
            "selection_content_sha256": selection_hash,
        }
        for method, available in selection["summary"]["availability"].items():
            summaries.append({
                "fold_id": fold_id, "method": method, "available_rules": available,
                "target_k": selection["summary"]["target_k"],
                "k_eff_four_methods": selection["summary"]["k_eff_four_methods"],
                "k_eff_three_rankers": selection["summary"]["k_eff_three_rankers"],
                "method_shortage": selection["summary"]["method_shortages"][method],
                "selected_count_four_method": len(selection["four_method_selected_rule_ids"][method]),
                "status": "PASS" if selection["summary"]["k_eff_four_methods"] > 0 else "INFEASIBLE_ZERO_K_EFF",
            })

    code_hash = sha256_file(Path(__file__))
    config_hash = sha256_file(config_path)
    run_id = f"weighted-selection-{config['config_id']}-{source_id[:12]}-cfg-{config_hash[:10]}-code-{code_hash[:10]}"
    output_root = ROOT / config["output_root"] / run_id
    if output_root.exists():
        raise WeightedSelectionError(f"Refusing to overwrite existing selection run: {output_root}")
    output_root.mkdir(parents=True)
    created = datetime.now(timezone.utc).isoformat()
    _write_csv(output_root / "selection_audit.csv", all_audit)
    _write_csv(output_root / "selection_summary.csv", summaries)
    lock_payload = {
        "run_id": run_id, "source_id": source_id, "step11_artifact_id": artifact_id,
        "regional_metrics_run_id": config["regional_metrics_run_id"], "config_sha256": config_hash,
        "folds": locks, "holdout_evaluation_performed": False,
    }
    _write_json(output_root / "selection_lock.json", lock_payload)
    outputs = [
        {"path": path.name, "size_bytes": path.stat().st_size, "sha256": sha256_file(path)}
        for path in sorted(output_root.iterdir()) if path.is_file()
    ]
    _write_json(output_root / "run_manifest.json", {
        "run_id": run_id, "status": "PASS", "created_utc": created, "source_id": source_id,
        "step11_artifact_id": artifact_id, "regional_metrics_run_id": config["regional_metrics_run_id"],
        "regional_metrics_manifest_sha256": sha256_file(metrics_manifest_path),
        "config_sha256": config_hash, "code_sha256": code_hash,
        "target_k": int(config["target_k"]), "stability_penalty_lambda": float(config["stability_penalty_lambda"]),
        "evidence_floor": config["evidence_floor"], "candidate_count": len(all_audit),
        "holdout_evaluation_performed": False,
        "stability_score_definition": "discovery-size-weighted mean confidence minus lambda times confidence range",
        "mean_weighting": config["mean_weighting"], "outputs": outputs,
    })
    return {"run_id": run_id, "output_dir": str(output_root), "fold_count": len(locks), "status": "PASS"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "stability_aware_extension/configs/selection_sensitivity_weighted_mean_v1.json")
    args = parser.parse_args(argv)
    try:
        result = run_weighted_selection(args.config)
    except Exception as exc:
        print(f"STATUS=FAIL\nERROR={type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(f"STATUS={result['status']}\nRUN_ID={result['run_id']}\nOUTPUT_DIR={result['output_dir']}\nFOLDS={result['fold_count']}\nHOLDOUT_EVALUATION=NOT_RUN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
