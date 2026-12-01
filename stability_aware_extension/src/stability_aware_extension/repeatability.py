"""Run one bounded S35 fold again and compare logical output fingerprints (S43)."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from stability_aware_extension.spark_mining import ROOT, _load_json, run_fp_growth, sha256_file


class RepeatabilityError(RuntimeError):
    """Raised when reference artifacts or the controlled rerun cannot be validated."""


def logical_fingerprint(records: Iterable[dict[str, Any]], sort_fields: tuple[str, ...]) -> tuple[str, int]:
    """Hash canonical record content independent of file/partition ordering."""
    normalized = [dict(record) for record in records]
    normalized.sort(key=lambda row: tuple(json.dumps(row.get(field), ensure_ascii=False, sort_keys=True, separators=(",", ":")) for field in sort_fields))
    digest = hashlib.sha256()
    for row in normalized:
        payload = json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
        digest.update(len(payload).to_bytes(8, "big"))
        digest.update(payload)
    return digest.hexdigest(), len(normalized)


def compare_fold_summaries(reference: dict[str, Any], rerun: dict[str, Any]) -> dict[str, Any]:
    """Compare count and parameter fields that must remain invariant on rerun."""
    fields = ("fold_id", "discovery_rows", "holdout_rows", "min_support", "minimum_support_count", "frequent_itemset_count", "candidate_rule_count")
    differences = {field: {"reference": reference.get(field), "rerun": rerun.get(field)}
                   for field in fields if reference.get(field) != rerun.get(field)}
    return {"counts_and_settings_match": not differences, "differences": differences}


def _verify_reference(root: Path, manifest: dict[str, Any], fold_id: str) -> dict[str, Any]:
    if manifest.get("status") != "PASS" or fold_id not in manifest.get("folds_completed", []):
        raise RepeatabilityError("Reference FP-Growth run must be PASS and contain the requested fold")
    required = (f"{fold_id}/fold_summary.json",)
    verified = {}
    for relative in required:
        entry = next((item for item in manifest.get("outputs", []) if item.get("path") == relative), None)
        path = root / relative
        if entry is None or not path.is_file() or path.stat().st_size != entry["size_bytes"] or sha256_file(path) != entry["sha256"]:
            raise RepeatabilityError(f"Reference fold summary missing or changed: {relative}")
        verified[relative] = entry
    for artifact in ("itemsets", "severity_rule_candidates"):
        prefix = f"{fold_id}/{artifact}/"
        entries = [item for item in manifest.get("outputs", []) if item.get("path", "").startswith(prefix)]
        if not entries:
            raise RepeatabilityError(f"Reference manifest contains no files for {artifact}")
        for entry in entries:
            path = root / entry["path"]
            if not path.is_file() or path.stat().st_size != entry["size_bytes"] or sha256_file(path) != entry["sha256"]:
                raise RepeatabilityError(f"Reference {artifact} output missing or changed: {entry['path']}")
    summary = _load_json(root / required[0])
    if summary.get("min_support") != manifest.get("min_support"):
        raise RepeatabilityError("Reference fold summary support differs from run manifest")
    return summary


def _logical_parquet_hash(spark, path: Path, columns: tuple[str, ...], sort_fields: tuple[str, ...]) -> tuple[str, int]:
    from pyspark.sql import functions as F

    frame = spark.read.parquet(str(path)).select(*columns)
    for field in ("items", "antecedent", "consequent"):
        if field in columns:
            frame = frame.withColumn(field, F.array_sort(F.col(field)))
    frame = frame.orderBy(*sort_fields)
    records = (row.asDict(recursive=True) for row in frame.toLocalIterator())
    return logical_fingerprint(records, sort_fields)


def run_repeatability(config_path: Path) -> dict[str, Any]:
    config = _load_json(config_path)
    fp_config_path = ROOT / config["fp_growth_config"]
    fp_config = _load_json(fp_config_path)
    reference_root = ROOT / fp_config["output_root"] / config["reference_run_id"]
    reference_manifest = _load_json(reference_root / "run_manifest.json")
    reference_summary = _verify_reference(reference_root, reference_manifest, config["fold_id"])
    if (reference_manifest.get("source_id") != fp_config["source_id"]
            or reference_manifest.get("step11_artifact_id") != fp_config["step11_artifact_id"]):
        raise RepeatabilityError("Reference FP-Growth provenance differs from configured source/STEP-11")
    if float(reference_manifest.get("min_support")) != float(config["min_support"]):
        raise RepeatabilityError("Repeatability support must match the reference run")

    config_hash = sha256_file(config_path)
    code_hash = sha256_file(Path(__file__))
    run_id = f"repeatability-{config['config_id']}-{fp_config['source_id'][:12]}-cfg-{config_hash[:10]}-code-{code_hash[:10]}-{config['fold_id']}"
    support_text = f"{float(config['min_support']):.6f}".replace(".", "p")
    expected_rerun_id = (
        f"spark-fpgrowth-{fp_config['config_id']}-{fp_config['source_id'][:12]}-"
        f"cfg-{sha256_file(fp_config_path)[:10]}-code-{sha256_file(Path(__file__).with_name('spark_mining.py'))[:10]}-"
        f"{config['fold_id']}-s{support_text}"
    )
    expected_rerun_root = ROOT / fp_config["output_root"] / expected_rerun_id
    if expected_rerun_root.exists():
        rerun_manifest_existing = _load_json(expected_rerun_root / "run_manifest.json")
        if rerun_manifest_existing.get("status") != "PASS":
            raise RepeatabilityError(f"A failed versioned rerun already exists and is preserved: {expected_rerun_root}")
        rerun_result = {"run_id": expected_rerun_id, "output_dir": str(expected_rerun_root), "status": "PASS"}
    else:
        rerun_result = run_fp_growth(fp_config_path, float(config["min_support"]), [config["fold_id"]], execution_scope="pilot")
    rerun_root = Path(rerun_result["output_dir"])
    rerun_manifest = _load_json(rerun_root / "run_manifest.json")
    if rerun_manifest.get("status") != "PASS" or rerun_manifest.get("run_id") != expected_rerun_id:
        raise RepeatabilityError("Controlled one-fold FP-Growth rerun did not produce the expected PASS run")
    _verify_reference(rerun_root, rerun_manifest, config["fold_id"])
    rerun_summary = _load_json(rerun_root / config["fold_id"] / "fold_summary.json")
    summary_check = compare_fold_summaries(reference_summary, rerun_summary)
    spark = None
    try:
        from pyspark.sql import SparkSession

        settings = config["spark"]
        spark = (
            SparkSession.builder.appName("BDA-EXT-S43-logical-repeatability-audit")
            .master(settings["master"])
            .config("spark.driver.memory", settings["driver_memory"])
            .config("spark.sql.shuffle.partitions", str(settings["shuffle_partitions"]))
            .config("spark.ui.enabled", "false")
            .config("spark.sql.warehouse.dir", "/tmp/bda-extension-spark-warehouse")
            .getOrCreate()
        )
        spark.sparkContext.setLogLevel("WARN")
        hashes: dict[str, dict[str, Any]] = {}
        for name, columns, order_fields in (
            ("itemsets", ("items", "freq"), ("items", "freq")),
            ("severity_rule_candidates", ("rule_id", "antecedent", "consequent", "severity_label", "joint_count", "antecedent_count", "consequent_count"), ("rule_id",)),
        ):
            ref_hash, ref_count = _logical_parquet_hash(spark, reference_root / config["fold_id"] / name, columns, order_fields)
            new_hash, new_count = _logical_parquet_hash(spark, rerun_root / config["fold_id"] / name, columns, order_fields)
            hashes[name] = {
                "reference_count": ref_count,
                "rerun_count": new_count,
                "reference_logical_sha256": ref_hash,
                "rerun_logical_sha256": new_hash,
                "match": ref_count == new_count and ref_hash == new_hash,
            }
    finally:
        if spark is not None:
            spark.stop()

    reproducible = summary_check["counts_and_settings_match"] and all(value["match"] for value in hashes.values())
    output_root = ROOT / config["output_root"] / run_id
    if output_root.exists():
        raise RepeatabilityError(f"Refusing to overwrite repeatability audit: {output_root}")
    output_root.mkdir(parents=True)
    audit = {
        "run_id": run_id,
        "status": "PASS",
        "repeatability_status": "PASS" if reproducible else "MISMATCH",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "source_id": fp_config["source_id"],
        "step11_artifact_id": fp_config["step11_artifact_id"],
        "reference_run_id": config["reference_run_id"],
        "rerun_run_id": rerun_manifest["run_id"],
        "fold_id": config["fold_id"],
        "min_support": config["min_support"],
        "reference_manifest_sha256": sha256_file(reference_root / "run_manifest.json"),
        "rerun_manifest_sha256": sha256_file(rerun_root / "run_manifest.json"),
        "reference_fold_summary": reference_summary,
        "rerun_fold_summary": rerun_summary,
        "summary_comparison": summary_check,
        "logical_artifact_comparisons": hashes,
        "interpretation": "Logical rows are compared in canonical sorted order; physical Parquet part-file hashes may differ.",
        "paper1_experiments_rerun": False,
    }
    audit_path = output_root / "integration_audit.json"
    audit_path.write_text(json.dumps(audit, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    manifest = {
        "run_id": run_id,
        "status": "PASS",
        "repeatability_status": audit["repeatability_status"],
        "config_sha256": config_hash,
        "code_sha256": code_hash,
        "source_id": fp_config["source_id"],
        "reference_run_id": config["reference_run_id"],
        "rerun_run_id": rerun_manifest["run_id"],
        "outputs": [{"path": "integration_audit.json", "size_bytes": audit_path.stat().st_size, "sha256": sha256_file(audit_path)}],
    }
    (output_root / "run_manifest.json").write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return {"run_id": run_id, "output_dir": str(output_root), "rerun_run_id": rerun_manifest["run_id"], "repeatability_status": audit["repeatability_status"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "stability_aware_extension/configs/repeatability_v1.json")
    args = parser.parse_args(argv)
    try:
        result = run_repeatability(args.config)
    except Exception as exc:
        print(f"STATUS=FAIL\nERROR={type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print("STATUS=PASS")
    print(f"RUN_ID={result['run_id']}")
    print(f"OUTPUT_DIR={result['output_dir']}")
    print(f"RERUN_RUN_ID={result['rerun_run_id']}")
    print(f"REPEATABILITY={result['repeatability_status']}")
    return 0 if result["repeatability_status"] == "PASS" else 3


if __name__ == "__main__":
    raise SystemExit(main())
