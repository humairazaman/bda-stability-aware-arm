"""Compare locked S38-S40 results without tuning on holdout outcomes (S41)."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from stability_aware_extension.spark_mining import ROOT, _load_json, sha256_file


class ComparisonError(RuntimeError):
    """Raised when locked comparison inputs or fold denominators are inconsistent."""


def paired_contrasts(rows: list[dict[str, Any]], reference: str = "four_method:stability") -> list[dict[str, Any]]:
    """Return within-fold rate contrasts and equal-fold means, without inference."""
    by_fold_method = {(row["fold_id"], row["method"]): row for row in rows}
    folds = sorted({row["fold_id"] for row in rows})
    methods = sorted({row["method"] for row in rows if row["method"] != reference})
    out: list[dict[str, Any]] = []
    for method in methods:
        differences = []
        for fold_id in folds:
            base = by_fold_method.get((fold_id, reference))
            other = by_fold_method.get((fold_id, method))
            if base is None or other is None:
                continue
            base_rate = float(base["retention_fraction_of_k_eff"])
            other_rate = float(other["retention_fraction_of_k_eff"])
            diff = base_rate - other_rate
            differences.append(diff)
            out.append({
                "fold_id": fold_id,
                "reference_method": reference,
                "comparison_method": method,
                "reference_retention": base_rate,
                "comparison_retention": other_rate,
                "retention_difference_reference_minus_comparison": diff,
                "interpretation": "descriptive_internal_holdout_only",
            })
        if differences:
            out.append({
                "fold_id": "EQUAL_FOLD_MEAN",
                "reference_method": reference,
                "comparison_method": method,
                "reference_retention": statistics.fmean(float(by_fold_method[(fold, reference)]["retention_fraction_of_k_eff"]) for fold in folds),
                "comparison_retention": statistics.fmean(float(by_fold_method[(fold, method)]["retention_fraction_of_k_eff"]) for fold in folds),
                "retention_difference_reference_minus_comparison": statistics.fmean(differences),
                "fold_count": len(differences),
                "interpretation": "descriptive_equal_fold_mean_no_significance_test",
            })
    return out


def prefix_sensitivity(lock: dict[str, Any], rule_rows: list[dict[str, str]], prefix_budget: int) -> list[dict[str, Any]]:
    """Evaluate a smaller prefix of already locked rankings from existing rule outcomes."""
    if prefix_budget <= 0:
        raise ComparisonError("prefix budget must be positive")
    metrics = {(row["fold_id"], row["rule_id"]): row for row in rule_rows}
    results: list[dict[str, Any]] = []
    for fold_id, fold in sorted(lock["folds"].items()):
        for method, ids in sorted(fold["four_method_selected_rule_ids"].items()):
            if prefix_budget > len(ids):
                raise ComparisonError(f"Prefix budget {prefix_budget} exceeds locked list for {fold_id}/{method}")
            selected = ids[:prefix_budget]
            chosen = []
            for rule_id in selected:
                row = metrics.get((fold_id, rule_id))
                if row is None:
                    raise ComparisonError(f"No holdout result for locked rule {fold_id}/{rule_id}")
                chosen.append(row)
            retained = sum(row["retained"] == "True" for row in chosen)
            evaluable = sum(row["evaluable"] == "True" for row in chosen)
            results.append({
                "fold_id": fold_id,
                "method": method,
                "sensitivity": f"locked_top_{prefix_budget}_prefix",
                "selected_count": len(chosen),
                "retained_count": retained,
                "retention_fraction": retained / len(chosen),
                "evaluable_count": evaluable,
                "support_mean": statistics.fmean(float(row["support"]) for row in chosen),
                "confidence_mean": statistics.fmean(float(row["confidence"]) for row in chosen if row["confidence"] != "null") if any(row["confidence"] != "null" for row in chosen) else None,
                "lift_mean": statistics.fmean(float(row["lift"]) for row in chosen if row["lift"] != "null") if any(row["lift"] != "null" for row in chosen) else None,
                "interpretation": "nested_budget_diagnostic_from_prelocked_main_ranking",
            })
    return results


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("\n", encoding="utf-8")
        return
    fields = list(dict.fromkeys(key for row in rows for key in row))
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: "null" if value is None else value for key, value in row.items()})


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _verify_files(run_root: Path, manifest: dict[str, Any], required: tuple[str, ...]) -> None:
    if manifest.get("status") != "PASS":
        raise ComparisonError("Comparison input run is not PASS")
    for relative in required:
        entry = next((item for item in manifest.get("outputs", []) if item.get("path") == relative), None)
        path = run_root / relative
        if entry is None or not path.is_file() or path.stat().st_size != entry["size_bytes"] or sha256_file(path) != entry["sha256"]:
            raise ComparisonError(f"Input file missing or fingerprint mismatch: {relative}")


def run_comparison(config_path: Path) -> dict[str, Any]:
    config = _load_json(config_path)
    evaluation_config = _load_json(ROOT / config["evaluation_config"])
    selection_config = _load_json(ROOT / config["selection_config"])
    evaluation_root = ROOT / evaluation_config["output_root"] / config["evaluation_run_id"]
    selection_root = ROOT / selection_config["output_root"] / config["selection_run_id"]
    evaluation_manifest = _load_json(evaluation_root / "run_manifest.json")
    selection_manifest = _load_json(selection_root / "run_manifest.json")
    if evaluation_manifest.get("holdout_evaluation_performed") is not True:
        raise ComparisonError("S40 input manifest does not confirm holdout evaluation")
    if evaluation_manifest.get("selection_run_id") != config["selection_run_id"]:
        raise ComparisonError("S40 run does not reference the configured selection run")
    if (evaluation_manifest.get("source_id") != selection_manifest.get("source_id")
            or evaluation_manifest.get("step11_artifact_id") != selection_manifest.get("step11_artifact_id")):
        raise ComparisonError("S40 and S38-S39 run provenance differs")
    _verify_files(evaluation_root, evaluation_manifest, ("selection_evaluation.csv", "holdout_rule_metrics.csv", "severity_evaluation.csv"))
    _verify_files(selection_root, selection_manifest, ("selection_audit.csv", "selection_summary.csv", "selection_lock.json"))
    lock_path = selection_root / "selection_lock.json"
    if sha256_file(lock_path) != evaluation_manifest.get("selection_lock_sha256"):
        raise ComparisonError("S40 evaluation lock fingerprint differs from the selection lock")
    lock = _load_json(lock_path)
    evaluation_rows = _read_csv(evaluation_root / "selection_evaluation.csv")
    rule_rows = _read_csv(evaluation_root / "holdout_rule_metrics.csv")
    fold_ids = set(lock.get("folds", {}))
    if fold_ids != {row["fold_id"] for row in evaluation_rows}:
        raise ComparisonError("Evaluation summaries do not cover the locked folds")
    expected_methods = 7
    for fold in fold_ids:
        subset = [row for row in evaluation_rows if row["fold_id"] == fold]
        if len(subset) != expected_methods:
            raise ComparisonError(f"Expected seven locked method summaries in {fold}, found {len(subset)}")
    for row in evaluation_rows:
        if row["selected_count"] != row["k_eff_denominator"] and int(row["k_eff_denominator"]) != 0:
            raise ComparisonError(f"Selection size differs from K_eff in {row['fold_id']}/{row['method']}")
        if row["status"] not in {"PASS", "INFEASIBLE_EMPTY_SELECTION"}:
            raise ComparisonError(f"Unexpected S40 method status: {row['status']}")

    contrasts = paired_contrasts(evaluation_rows)
    prefix_rows = prefix_sensitivity(lock, rule_rows, int(config["prefix_budget"]))
    readiness = [
        {"variant": "min_support_0.005", "status": "NOT_RUN_REQUIRES_NEW_FP_GROWTH_UNIVERSE", "reason": "Existing S35 candidates were mined at minSupport 0.01."},
        {"variant": "min_support_0.02", "status": "NOT_RUN_REQUIRES_NEW_FP_GROWTH_UNIVERSE", "reason": "Existing S35 candidates were mined at minSupport 0.01."},
        {"variant": f"budget_{config['prefix_budget']}", "status": "COMPUTED_LOCKED_PREFIX_DIAGNOSTIC", "reason": "Uses the prefix of rule IDs locked before holdout evaluation; does not change ranking."},
        {"variant": "budget_50", "status": "NOT_RUN_REQUIRES_NEW_LOCK_AND_EVALUATION", "reason": "Only K=25 selections were locked and evaluated."},
        {"variant": "stability_lambda_0_or_1", "status": "NOT_RUN_POST_HOLDOUT_SELECTION_LOCK_REQUIRED", "reason": "Would create new selected IDs after main holdout outcomes were opened."},
        {"variant": "doubled_discovery_evidence_floor", "status": "NOT_RUN_POST_HOLDOUT_SELECTION_LOCK_REQUIRED", "reason": "Would change the primary discovery eligibility pool and selected IDs."},
        {"variant": "discovery_size_weighted_mean", "status": "NOT_RUN_POST_HOLDOUT_SELECTION_LOCK_REQUIRED", "reason": "Would change ranking and selected IDs after main holdout outcomes were opened."},
    ]
    source_id = evaluation_manifest["source_id"]
    config_hash = sha256_file(config_path)
    code_hash = sha256_file(Path(__file__))
    run_id = f"comparison-{config['config_id']}-{source_id[:12]}-cfg-{config_hash[:10]}-code-{code_hash[:10]}"
    output_root = ROOT / config["output_root"] / run_id
    if output_root.exists():
        raise ComparisonError(f"Refusing to overwrite existing comparison run: {output_root}")
    output_root.mkdir(parents=True)

    # Preserve all seven method summaries and add equal-fold means for each method.
    comparison_rows: list[dict[str, Any]] = list(evaluation_rows)
    for method in sorted({row["method"] for row in evaluation_rows}):
        subset = [row for row in evaluation_rows if row["method"] == method]
        if len(subset) != len(fold_ids):
            raise ComparisonError(f"Method does not have one summary in every fold: {method}")
        fields = (
            "retention_fraction_of_k_eff", "evaluable_fraction", "support_floor_qualified_fraction",
            "mean_holdout_support", "mean_holdout_confidence", "mean_holdout_lift",
            "predictive_antecedent_coverage", "median_absolute_confidence_shift", "median_absolute_lift_shift",
        )
        aggregate: dict[str, Any] = {"fold_id": "EQUAL_FOLD_MEAN", "method": method, "status": "DESCRIPTIVE"}
        for field in fields:
            values = [float(row[field]) for row in subset if row.get(field) not in (None, "", "null")]
            aggregate[field] = statistics.fmean(values) if values else None
        aggregate["selected_count"] = ";".join(row["selected_count"] for row in subset)
        aggregate["k_eff_denominator"] = ";".join(row["k_eff_denominator"] for row in subset)
        aggregate["retained_count"] = ";".join(row["retained_count"] for row in subset)
        aggregate["fold_count"] = len(subset)
        comparison_rows.append(aggregate)

    _write_csv(output_root / "method_comparison.csv", comparison_rows)
    _write_csv(output_root / "paired_fold_contrasts.csv", contrasts)
    _write_csv(output_root / "budget_prefix_sensitivity.csv", prefix_rows)
    _write_csv(output_root / "sensitivity_readiness.csv", readiness)
    outputs = [
        {"path": path.name, "size_bytes": path.stat().st_size, "sha256": sha256_file(path)}
        for path in sorted(output_root.iterdir()) if path.is_file()
    ]
    manifest = {
        "run_id": run_id,
        "status": "PASS",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "source_id": source_id,
        "selection_run_id": config["selection_run_id"],
        "evaluation_run_id": config["evaluation_run_id"],
        "selection_lock_sha256": sha256_file(lock_path),
        "evaluation_manifest_sha256": sha256_file(evaluation_root / "run_manifest.json"),
        "config_sha256": config_hash,
        "code_sha256": code_hash,
        "fold_count": len(fold_ids),
        "summary_rows": len(evaluation_rows),
        "holdout_rule_rows": len(rule_rows),
        "inference_performed": False,
        "holdout_outcomes_reused_only_for_locked_methods_and_nested_budget_prefix": True,
        "sensitivity_variants_not_run": [row["variant"] for row in readiness if row["status"].startswith("NOT_RUN")],
        "outputs": outputs,
    }
    _write_json(output_root / "run_manifest.json", manifest)
    return {"run_id": run_id, "output_dir": str(output_root), "status": "PASS", "fold_count": len(fold_ids)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "stability_aware_extension/configs/comparison_v1.json")
    args = parser.parse_args(argv)
    try:
        result = run_comparison(args.config)
    except Exception as exc:
        print(f"STATUS=FAIL\nERROR={type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(f"STATUS={result['status']}")
    print(f"RUN_ID={result['run_id']}")
    print(f"OUTPUT_DIR={result['output_dir']}")
    print(f"FOLDS={result['fold_count']}")
    print("INFERENCE=NOT_RUN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
