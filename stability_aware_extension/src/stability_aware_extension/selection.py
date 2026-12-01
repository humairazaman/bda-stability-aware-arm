"""Discovery-only stability and baseline rule selection (S38-S39).

This module consumes verified S37 regional counts. It writes deterministic
rankings and selection locks; it does not read holdout transactions or evaluate
selected rules on a held-out province.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from stability_aware_extension.spark_mining import ROOT, MiningError, _load_json, sha256_file


class SelectionError(RuntimeError):
    """Raised when regional input, eligibility, or selection contracts fail."""


def _number(value: Any, field: str) -> float | None:
    if value in (None, "", "null", "None"):
        return None
    number = float(value)
    if not math.isfinite(number):
        raise SelectionError(f"Non-finite value in {field}")
    return number


def _validate_region_row(row: dict[str, Any]) -> dict[str, Any]:
    parsed = dict(row)
    for key in ("n_region", "antecedent_count", "consequent_count", "joint_count"):
        try:
            parsed[key] = int(row[key])
        except (KeyError, TypeError, ValueError) as exc:
            raise SelectionError(f"Invalid integer count {key}: {row.get(key)!r}") from exc
    n, a, y, j = (parsed[key] for key in ("n_region", "antecedent_count", "consequent_count", "joint_count"))
    if n <= 0 or min(a, y, j) < 0 or max(a, y, j) > n:
        raise SelectionError("Regional counts violate population bounds")
    if not max(0, a + y - n) <= j <= min(a, y):
        raise SelectionError("Regional joint count violates contingency-table bounds")
    expected = {
        "antecedent_coverage": a / n,
        "support": j / n,
        "confidence": j / a if a else None,
        "lift": (j * n) / (a * y) if a and y else None,
    }
    for key, target in expected.items():
        recorded = _number(row.get(key), key)
        if target is None:
            if recorded is not None:
                raise SelectionError(f"Expected undefined {key}, found {recorded}")
        elif recorded is None or not math.isclose(recorded, target, rel_tol=1e-10, abs_tol=1e-12):
            raise SelectionError(f"Recorded {key} does not match integer counts")
        parsed[key] = target
    return parsed


def pool_rule(regional_rows: list[dict[str, Any]], penalty_lambda: float, evidence_floor: dict[str, Any]) -> dict[str, Any]:
    """Pool two discovery-region counts and compute eligibility and stability."""
    if len(regional_rows) != 2 or len({row["region"] for row in regional_rows}) != 2:
        raise SelectionError("Each candidate must have exactly one row for each of two discovery regions")
    rows = [_validate_region_row(row) for row in regional_rows]
    invariant_fields = ("fold_id", "rule_id", "antecedent", "consequent", "severity_label", "source_id", "step11_artifact_id")
    for field in invariant_fields:
        if len({row[field] for row in rows}) != 1:
            raise SelectionError(f"Candidate metadata differs across regions: {field}")
    if penalty_lambda < 0 or not math.isfinite(penalty_lambda):
        raise SelectionError("stability penalty lambda must be finite and nonnegative")

    ns = [row["n_region"] for row in rows]
    antecedents = [row["antecedent_count"] for row in rows]
    consequents = [row["consequent_count"] for row in rows]
    joints = [row["joint_count"] for row in rows]
    confidences = [row["confidence"] for row in rows]
    lifts = [row["lift"] for row in rows]
    supports = [row["support"] for row in rows]
    evidence = []
    for n, a, j, lift in zip(ns, antecedents, joints, lifts):
        support_ok = j * int(evidence_floor["min_support_denominator"]) >= n * int(evidence_floor["min_support_numerator"])
        evidence.append(
            a >= int(evidence_floor["min_antecedent_count"])
            and j >= int(evidence_floor["min_joint_count"])
            and support_ok
        )
    positive_lift = [lift is not None and lift > 1.0 for lift in lifts]
    eligible = all(evidence) and all(positive_lift) and all(value is not None for value in confidences)
    reasons = []
    if not all(evidence):
        reasons.append("regional_evidence_floor")
    if not all(positive_lift):
        reasons.append("regional_lift_not_above_one_or_undefined")
    if any(value is None for value in confidences):
        reasons.append("undefined_regional_confidence")

    n_pool, a_pool, y_pool, j_pool = sum(ns), sum(antecedents), sum(consequents), sum(joints)
    confidence_pool = j_pool / a_pool if a_pool else None
    lift_pool = (j_pool * n_pool) / (a_pool * y_pool) if a_pool and y_pool else None
    support_pool = j_pool / n_pool
    mean_confidence = sum(confidences) / len(confidences) if all(v is not None for v in confidences) else None
    instability = max(confidences) - min(confidences) if all(v is not None for v in confidences) else None
    stability_score = mean_confidence - penalty_lambda * instability if mean_confidence is not None else None
    return {
        "fold_id": rows[0]["fold_id"],
        "rule_id": rows[0]["rule_id"],
        "antecedent": rows[0]["antecedent"],
        "consequent": rows[0]["consequent"],
        "severity_label": rows[0]["severity_label"],
        "source_id": rows[0]["source_id"],
        "step11_artifact_id": rows[0]["step11_artifact_id"],
        "discovery_regions": ";".join(sorted(row["region"] for row in rows)),
        "regional_n": json.dumps(ns),
        "regional_antecedent_counts": json.dumps(antecedents),
        "regional_consequent_counts": json.dumps(consequents),
        "regional_joint_counts": json.dumps(joints),
        "regional_support": json.dumps(supports),
        "regional_confidence": json.dumps(confidences),
        "regional_lift": json.dumps(lifts),
        "evidence_coverage": sum(evidence) / len(evidence),
        "pooled_n": n_pool,
        "pooled_antecedent_count": a_pool,
        "pooled_consequent_count": y_pool,
        "pooled_joint_count": j_pool,
        "pooled_support": support_pool,
        "pooled_confidence": confidence_pool,
        "pooled_lift": lift_pool,
        "mean_discovery_confidence": mean_confidence,
        "confidence_range": instability,
        "stability_score": stability_score,
        "primary_eligible": eligible,
        "exclusion_reason": ";".join(reasons),
    }


def rank_and_select(candidate_rows: list[dict[str, Any]], target_k: int, confidence_filter: float) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Rank the four prespecified methods with shared-budget diagnostics."""
    if target_k <= 0 or not math.isfinite(confidence_filter):
        raise SelectionError("target_k must be positive and confidence filter finite")
    pool = [row for row in candidate_rows if row["primary_eligible"]]
    selectors = {
        "stability": sorted(pool, key=lambda row: (-row["stability_score"], -min(json.loads(row["regional_lift"])), -row["pooled_support"], row["rule_id"])),
        "pooled_confidence": sorted(pool, key=lambda row: (-row["pooled_confidence"], -row["pooled_support"], row["rule_id"])),
        "pooled_lift": sorted(pool, key=lambda row: (-row["pooled_lift"], -row["pooled_support"], row["rule_id"])),
        "confidence_filter_support": sorted(
            [row for row in pool if row["pooled_confidence"] is not None and row["pooled_confidence"] >= confidence_filter],
            key=lambda row: (-row["pooled_support"], row["rule_id"]),
        ),
    }
    availability = {method: len(rows) for method, rows in selectors.items()}
    k_eff_four = min(target_k, *availability.values())
    k_eff_three = min(target_k, *(availability[name] for name in ("stability", "pooled_confidence", "pooled_lift")))
    selected = {
        method: [row["rule_id"] for row in rows[:k_eff_four]]
        for method, rows in selectors.items()
    }
    selected_three = {
        method: [row["rule_id"] for row in selectors[method][:k_eff_three]]
        for method in ("stability", "pooled_confidence", "pooled_lift")
    }
    by_id = {row["rule_id"]: row for row in candidate_rows}

    def composition(rule_ids: list[str]) -> dict[str, dict[str, int]]:
        severity_counts: dict[str, int] = {}
        antecedent_lengths: dict[str, int] = {}
        for rule_id in rule_ids:
            row = by_id[rule_id]
            label = str(row.get("severity_label", "UNKNOWN"))
            severity_counts[label] = severity_counts.get(label, 0) + 1
            try:
                length = len(json.loads(row["antecedent"]))
            except (KeyError, TypeError, json.JSONDecodeError):
                continue
            key = str(length)
            antecedent_lengths[key] = antecedent_lengths.get(key, 0) + 1
        return {"severity_counts": severity_counts, "antecedent_length_counts": antecedent_lengths}

    summary = {
        "target_k": target_k,
        "availability": availability,
        "k_eff_four_methods": k_eff_four,
        "four_method_comparison_feasible": k_eff_four > 0,
        "k_eff_three_rankers": k_eff_three,
        "three_ranker_comparison_feasible": k_eff_three > 0,
        "method_shortages": {method: max(0, target_k - count) for method, count in availability.items()},
        "four_method_selected_composition": {method: composition(rule_ids) for method, rule_ids in selected.items()},
        "three_ranker_selected_composition": {method: composition(rule_ids) for method, rule_ids in selected_three.items()},
    }
    return pool, {"summary": summary, "four_method_selected_rule_ids": selected, "three_ranker_selected_rule_ids": selected_three, "ranked_rule_ids": {method: [row["rule_id"] for row in rows] for method, rows in selectors.items()}}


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


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _verify_metrics_run(metrics_root: Path, manifest: dict[str, Any], config: dict[str, Any]) -> None:
    if manifest.get("status") != "PASS" or manifest.get("stability_scoring_performed") is not False:
        raise SelectionError("Input regional-metrics run must be PASS and must not contain selection results")
    if manifest.get("run_id") != config["regional_metrics_run_id"]:
        raise SelectionError("Regional-metrics run ID does not match configuration")
    for relative in ("regional_metrics.csv", "fold_summary.csv"):
        entry = next((item for item in manifest.get("outputs", []) if item.get("path") == relative), None)
        path = metrics_root / relative
        if entry is None or not path.is_file() or path.stat().st_size != entry["size_bytes"] or sha256_file(path) != entry["sha256"]:
            raise SelectionError(f"Regional-metrics input missing or fingerprint mismatch: {relative}")


def run_selection(config_path: Path) -> dict[str, Any]:
    config = _load_json(config_path)
    metrics_config_path = ROOT / config["regional_metrics_config"]
    metrics_config = _load_json(metrics_config_path)
    metrics_root = ROOT / metrics_config["output_root"] / config["regional_metrics_run_id"]
    metrics_manifest_path = metrics_root / "run_manifest.json"
    metrics_manifest = _load_json(metrics_manifest_path)
    _verify_metrics_run(metrics_root, metrics_manifest, config)
    source_id = metrics_manifest["source_id"]
    artifact_id = metrics_manifest["step11_artifact_id"]
    if source_id != metrics_config.get("source_id", source_id):
        raise SelectionError("Regional metrics source provenance mismatch")

    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in _read_csv(metrics_root / "regional_metrics.csv"):
        if row["source_id"] != source_id or row["step11_artifact_id"] != artifact_id:
            raise SelectionError("Regional metric row provenance differs from its manifest")
        grouped.setdefault((row["fold_id"], row["rule_id"]), []).append(row)
    if not grouped:
        raise SelectionError("Regional metrics input contains no candidate rows")

    floor = config["evidence_floor"]
    all_audit: list[dict[str, Any]] = []
    summaries: list[dict[str, Any]] = []
    locks: dict[str, Any] = {}
    for fold_id in sorted({key[0] for key in grouped}):
        fold_candidates = []
        for key in sorted(k for k in grouped if k[0] == fold_id):
            candidate = pool_rule(grouped[key], float(config["stability_penalty_lambda"]), floor)
            fold_candidates.append(candidate)
        primary_pool, selection = rank_and_select(fold_candidates, int(config["target_k"]), float(config["pooled_confidence_filter"]))
        if len({row["rule_id"] for row in fold_candidates}) != len(fold_candidates):
            raise SelectionError(f"Duplicate candidate rule IDs found in {fold_id}")
        rank_maps: dict[str, dict[str, int]] = {}
        for method, ordered_ids in selection["ranked_rule_ids"].items():
            rank_maps[method] = {rule_id: index + 1 for index, rule_id in enumerate(ordered_ids)}
        audit_fold = []
        for candidate in fold_candidates:
            row = dict(candidate)
            for method in ("stability", "pooled_confidence", "pooled_lift", "confidence_filter_support"):
                row[f"rank_{method}"] = rank_maps[method].get(candidate["rule_id"])
            audit_fold.append(row)
        all_audit.extend(audit_fold)
        digest_payload = json.dumps(selection, sort_keys=True, separators=(",", ":")).encode("utf-8")
        selection_hash = hashlib.sha256(digest_payload).hexdigest()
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
                "fold_id": fold_id,
                "method": method,
                "available_rules": available,
                "target_k": selection["summary"]["target_k"],
                "k_eff_four_methods": selection["summary"]["k_eff_four_methods"],
                "k_eff_three_rankers": selection["summary"]["k_eff_three_rankers"],
                "method_shortage": selection["summary"]["method_shortages"][method],
                "selected_count_four_method": len(selection["four_method_selected_rule_ids"][method]),
                "status": "PASS" if selection["summary"]["k_eff_four_methods"] > 0 else "INFEASIBLE_ZERO_K_EFF",
            })

    if not all_audit or not locks:
        raise SelectionError("Selection did not produce fold outputs")
    code_hash = sha256_file(Path(__file__))
    config_hash = sha256_file(config_path)
    run_id = f"selection-{config['config_id']}-{source_id[:12]}-cfg-{config_hash[:10]}-code-{code_hash[:10]}"
    output_root = ROOT / config["output_root"] / run_id
    if output_root.exists():
        raise SelectionError(f"Refusing to overwrite existing selection run: {output_root}")
    output_root.mkdir(parents=True)
    started = datetime.now(timezone.utc).isoformat()
    _write_csv(output_root / "selection_audit.csv", all_audit)
    _write_csv(output_root / "selection_summary.csv", summaries)
    lock_payload = {
        "run_id": run_id,
        "source_id": source_id,
        "step11_artifact_id": artifact_id,
        "regional_metrics_run_id": config["regional_metrics_run_id"],
        "config_sha256": config_hash,
        "folds": locks,
        "holdout_evaluation_performed": False,
    }
    _write_json(output_root / "selection_lock.json", lock_payload)
    outputs = [
        {"path": path.name, "size_bytes": path.stat().st_size, "sha256": sha256_file(path)}
        for path in sorted(output_root.iterdir()) if path.is_file()
    ]
    manifest = {
        "run_id": run_id,
        "status": "PASS",
        "created_utc": started,
        "source_id": source_id,
        "step11_artifact_id": artifact_id,
        "regional_metrics_run_id": config["regional_metrics_run_id"],
        "regional_metrics_manifest_sha256": sha256_file(metrics_manifest_path),
        "config_sha256": config_hash,
        "code_sha256": code_hash,
        "target_k": int(config["target_k"]),
        "stability_penalty_lambda": float(config["stability_penalty_lambda"]),
        "evidence_floor": floor,
        "candidate_count": len(all_audit),
        "holdout_evaluation_performed": False,
        "stability_score_definition": "equal-weight mean discovery confidence minus lambda times confidence range",
        "outputs": outputs,
    }
    _write_json(output_root / "run_manifest.json", manifest)
    return {"run_id": run_id, "output_dir": str(output_root), "fold_count": len(locks), "status": "PASS"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "stability_aware_extension/configs/selection_v1.json")
    args = parser.parse_args(argv)
    try:
        result = run_selection(args.config)
    except Exception as exc:
        print(f"STATUS=FAIL\nERROR={type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(f"STATUS={result['status']}")
    print(f"RUN_ID={result['run_id']}")
    print(f"OUTPUT_DIR={result['output_dir']}")
    print(f"FOLDS={result['fold_count']}")
    print("HOLDOUT_EVALUATION=NOT_RUN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
