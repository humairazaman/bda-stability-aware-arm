"""Generate a versioned descriptive S42 report and SVG figures from verified outputs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import math
import statistics
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from stability_aware_extension.spark_mining import ROOT, _load_json, sha256_file


class AnalysisError(RuntimeError):
    """Raised when a verified run or report input contract is invalid."""


COLORS = {"FATAL": "#b42318", "MAJOR": "#d97706", "MINOR": "#2563eb", "UNKNOWN": "#64748b"}
METHOD_LABELS = {
    "four_method:stability": "Stability",
    "four_method:pooled_confidence": "Pooled confidence",
    "four_method:pooled_lift": "Pooled lift",
    "four_method:confidence_filter_support": "Confidence filter / support",
    "three_ranker:stability": "Stability (3-ranker)",
    "three_ranker:pooled_confidence": "Pooled confidence (3-ranker)",
    "three_ranker:pooled_lift": "Pooled lift (3-ranker)",
}


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def verify_run(run_root: Path, expected_source_id: str, required_outputs: list[str]) -> dict[str, Any]:
    manifest_path = run_root / "run_manifest.json"
    manifest = _load_json(manifest_path)
    if manifest.get("status") != "PASS":
        raise AnalysisError(f"Input run is not PASS: {run_root}")
    if manifest.get("source_id") != expected_source_id:
        raise AnalysisError(f"Input source ID mismatch: {run_root}")
    for relative in required_outputs:
        entry = next((row for row in manifest.get("outputs", []) if row.get("path") == relative), None)
        path = run_root / relative
        if entry is None or not path.is_file() or path.stat().st_size != entry["size_bytes"] or sha256_file(path) != entry["sha256"]:
            raise AnalysisError(f"Required input missing or fingerprint mismatch: {path}")
    return manifest


def render_horizontal_bars(title: str, axis_label: str, rows: list[tuple[str, float]], filename: Path, *, maximum: float = 1.0) -> None:
    width, row_height, top, left, right = 1120, 32, 105, 330, 70
    height = top + max(1, len(rows)) * row_height + 90
    plot_width = width - left - right
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">']
    parts += ['<rect width="100%" height="100%" fill="#ffffff"/>', f'<text x="{width/2}" y="38" text-anchor="middle" font-family="Arial" font-size="24" font-weight="700">{html.escape(title)}</text>']
    parts.append(f'<text x="{left + plot_width/2}" y="{height-20}" text-anchor="middle" font-family="Arial" font-size="15">{html.escape(axis_label)}</text>')
    for tick in range(0, 6):
        val = maximum * tick / 5
        x = left + plot_width * tick / 5
        parts.append(f'<line x1="{x:.1f}" y1="{top-10}" x2="{x:.1f}" y2="{height-55}" stroke="#e2e8f0"/>')
        parts.append(f'<text x="{x:.1f}" y="{height-35}" text-anchor="middle" font-family="Arial" font-size="12">{val:.2f}</text>')
    for index, (label, value) in enumerate(rows):
        y = top + index * row_height
        safe = min(max(0.0, value), maximum)
        bar_width = plot_width * safe / maximum
        parts.append(f'<text x="{left-12}" y="{y+17}" text-anchor="end" font-family="Arial" font-size="12">{html.escape(label)}</text>')
        parts.append(f'<rect x="{left}" y="{y}" width="{bar_width:.2f}" height="20" rx="3" fill="#2563eb"/>')
        parts.append(f'<text x="{min(left+bar_width+7,width-right-4):.1f}" y="{y+16}" font-family="Arial" font-size="12">{value:.3f}</text>')
    parts.append('</svg>')
    filename.write_text("\n".join(parts) + "\n", encoding="utf-8")


def render_class_heatmap(rows: list[dict[str, str]], filename: Path) -> None:
    folds = ["holdout_bangkok", "holdout_chonburi", "holdout_nakhon_ratchasima"]
    methods = ["stability", "pooled_confidence", "pooled_lift", "confidence_filter_support"]
    labels = ["FATAL", "MAJOR", "MINOR"]
    values = {(r["fold_id"], r["method"].split(":", 1)[-1], r["severity_label"]): (None if r["retention_fraction"] in ("", "null") else float(r["retention_fraction"])) for r in rows if r["method"].startswith("four_method:")}
    width, left, top, cell_w, cell_h = 1080, 360, 120, 190, 38
    height = top + len(folds) * len(methods) * cell_h + 80
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">', '<rect width="100%" height="100%" fill="white"/>', f'<text x="540" y="42" text-anchor="middle" font-family="Arial" font-size="23" font-weight="700">Holdout retention by severity class</text>']
    for j, label in enumerate(labels):
        parts.append(f'<text x="{left+j*cell_w+cell_w/2}" y="95" text-anchor="middle" font-family="Arial" font-size="14">{label}</text>')
    row_index = 0
    for fold in folds:
        for method in methods:
            y = top + row_index * cell_h
            method_label = METHOD_LABELS[f"four_method:{method}"]
            parts.append(f'<text x="{left-12}" y="{y+24}" text-anchor="end" font-family="Arial" font-size="12">{fold.replace("holdout_", "")} · {html.escape(method_label)}</text>')
            for j, label in enumerate(labels):
                value = values.get((fold, method, label))
                if value is None:
                    fill, text = "#e2e8f0", "NA"
                else:
                    red = int(230 - 120 * value)
                    green = int(245 - 20 * value)
                    blue = int(240 - 140 * value)
                    fill, text = f"rgb({red},{green},{blue})", f"{value:.2f}"
                x = left + j * cell_w
                parts.append(f'<rect x="{x}" y="{y}" width="{cell_w-4}" height="30" rx="3" fill="{fill}" stroke="#ffffff"/>')
                parts.append(f'<text x="{x+cell_w/2}" y="{y+20}" text-anchor="middle" font-family="Arial" font-size="13">{text}</text>')
            row_index += 1
    parts.append('</svg>')
    filename.write_text("\n".join(parts) + "\n", encoding="utf-8")


def render_stability_scatter(rows: list[dict[str, str]], filename: Path) -> int:
    points = []
    for row in rows:
        if row.get("primary_eligible") != "True" or row.get("stability_score") in (None, "", "null"):
            continue
        lift = json.loads(row["regional_lift"])
        x_value = min(float(value) for value in lift if value is not None)
        score = float(row["stability_score"])
        points.append((x_value, score, row.get("severity_label", "UNKNOWN")))
    width, height, left, top, right, bottom = 1000, 650, 100, 95, 70, 95
    max_x = max((p[0] for p in points), default=2.0)
    max_x = max(1.1, max_x)
    max_y = max((p[1] for p in points), default=1.0)
    min_y = min((p[1] for p in points), default=0.0)
    y_range = max(0.05, max_y - min_y)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">', '<rect width="100%" height="100%" fill="white"/>', '<text x="500" y="38" text-anchor="middle" font-family="Arial" font-size="22" font-weight="700">Discovery stability score vs minimum regional lift</text>']
    plot_w, plot_h = width-left-right, height-top-bottom
    for i in range(6):
        x = left + plot_w * i / 5
        xv = max_x * i / 5
        parts.extend([f'<line x1="{x:.1f}" y1="{top}" x2="{x:.1f}" y2="{top+plot_h}" stroke="#e2e8f0"/>', f'<text x="{x:.1f}" y="{top+plot_h+24}" text-anchor="middle" font-family="Arial" font-size="12">{xv:.2f}</text>'])
        y = top + plot_h * i / 5
        yv = max_y - y_range * i / 5
        parts.extend([f'<line x1="{left}" y1="{y:.1f}" x2="{left+plot_w}" y2="{y:.1f}" stroke="#e2e8f0"/>', f'<text x="{left-10}" y="{y+4:.1f}" text-anchor="end" font-family="Arial" font-size="12">{yv:.3f}</text>'])
    for x_value, score, label in points:
        x = left + min(x_value, max_x) / max_x * plot_w
        y = top + (max_y-score) / y_range * plot_h
        parts.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="3" fill="{COLORS.get(label, COLORS["UNKNOWN"])}" fill-opacity="0.62"/>')
    parts.append(f'<text x="{left+plot_w/2}" y="{height-25}" text-anchor="middle" font-family="Arial" font-size="15">Minimum lift across discovery regions</text>')
    parts.append(f'<text transform="translate(25 {top+plot_h/2}) rotate(-90)" text-anchor="middle" font-family="Arial" font-size="15">Stability score</text>')
    parts.append(f'<text x="{left}" y="{height-5}" font-family="Arial" font-size="12">Eligible discovery candidates shown: {len(points)}. Colors: FATAL red, MAJOR amber, MINOR blue.</text>')
    parts.append('</svg>')
    filename.write_text("\n".join(parts) + "\n", encoding="utf-8")
    return len(points)


def render_runtime(rows: list[tuple[str, float, float | None]], filename: Path) -> None:
    width, height, left, top, row_h = 1400, 380, 300, 100, 48
    maximum = max((row[1] for row in rows), default=1.0) * 1.1
    plot_w = width - left - 350
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">', '<rect width="100%" height="100%" fill="white"/>', f'<text x="{width/2}" y="38" text-anchor="middle" font-family="Arial" font-size="22" font-weight="700">Observed extension stage runtime</text>']
    for i, (label, seconds, memory) in enumerate(rows):
        y = top + i * row_h
        parts.append(f'<text x="{left-12}" y="{y+18}" text-anchor="end" font-family="Arial" font-size="13">{html.escape(label)}</text>')
        bar = plot_w * seconds / maximum
        note = f"{seconds:.1f}s; MemAvailable before={memory:.3f} GiB" if memory is not None else f"{seconds:.1f}s; pre-run memory UNKNOWN"
        parts.append(f'<rect x="{left}" y="{y}" width="{bar:.2f}" height="22" rx="3" fill="#0f766e"/>')
        parts.append(f'<text x="{left+bar+8:.1f}" y="{y+17}" font-family="Arial" font-size="12">{html.escape(note)}</text>')
    parts.append(f'<text x="{width/2}" y="350" text-anchor="middle" font-family="Arial" font-size="13">Elapsed wall-clock seconds; no peak process RSS was recorded.</text>')
    parts.append('</svg>')
    filename.write_text("\n".join(parts) + "\n", encoding="utf-8")


def _report_markdown(summary: dict[str, Any], output_root: Path, figure_root: Path) -> str:
    methods = summary["equal_fold_mean_retention"]
    lines = [
        "# Stability-Aware Extension: Descriptive Results Report",
        "",
        f"Analysis run: `{summary['run_id']}`  ",
        f"Source ID: `{summary['source_id']}`  ",
        f"Selection run: `{summary['selection_run_id']}`  ",
        f"Evaluation run: `{summary['evaluation_run_id']}`  ",
        "",
        "## Scope and interpretation",
        "",
        "This report summarizes the verified discovery-only mining, locked selector outputs, and leave-one-region-out evaluations for the existing TRAMS source snapshot. All three provinces were previously examined in Paper 1; the folds are internal geographic holdouts on a known source snapshot, not external validation. Results are descriptive, and no inferential test was run.",
        "",
        "## Equal-fold mean retention",
        "",
        "| Selector | Equal-fold mean retention |",
        "|---|---:|",
    ]
    for method, value in methods.items():
        lines.append(f"| {method} | {value:.4f} |")
    lines += ["", "## Paired stability versus pooled confidence", "", "| Holdout fold | Retention difference (stability − pooled confidence) |", "|---|---:|"]
    for fold, value in summary["stability_minus_pooled_confidence_by_fold"].items():
        lines.append(f"| {fold} | {value:.4f} |")
    lines += ["", "The equal-fold mean paired difference is **{:.4f}** over {} folds. This is descriptive; no significance test was run.".format(summary["stability_minus_pooled_confidence_equal_fold_mean"], summary["fold_count"]), "", "## Primary retention by fold", "", "| Holdout fold | Stability | Pooled confidence | Pooled lift | Confidence filter / support |", "|---|---:|---:|---:|---:|"]
    for fold, values in summary["primary_retention_by_fold"].items():
        lines.append(f"| {fold} | {values['stability']:.2f} | {values['pooled_confidence']:.2f} | {values['pooled_lift']:.2f} | {values['confidence_filter_support']:.2f} |")
    lines += ["", "## Mining and eligible candidate counts", "", "| Fold | Discovery transactions | Frequent itemsets | Severity candidates | Primary-pool candidates | Holdout transactions |", "|---|---:|---:|---:|---:|---:|"]
    for fold, values in summary["fold_population_and_candidates"].items():
        lines.append(f"| {fold} | {values['discovery_transactions']} | {values['frequent_itemsets']} | {values['severity_candidates']} | {values['primary_pool_candidates']} | {values['holdout_transactions']} |")
    lines += ["", "## Registered sensitivity status", ""]
    for row in summary["sensitivity_readiness"]:
        lines.append(f"- `{row['variant']}` — **{row['status']}**: {row['reason']}")
    lines += ["", "## Figures", ""]
    for path in sorted(figure_root.glob("*.svg")):
        lines.append(f"- `{path.relative_to(ROOT).as_posix()}`")
    lines += ["", "## Reproducibility and limitations", "", f"Verified input manifests: {', '.join(f'`{name}`' for name in summary['verified_runs'])}.", "", "The primary holdout output contains four locked methods per fold plus a separately labeled three-ranker comparison. The top-10 budget plot is a nested prefix of the prelocked K=25 ranking. Alternative support thresholds require new mining universes. Alternative lambdas, discovery floors, and weighted ranking require new selection locks; they are not evaluated here because the main holdout outcomes have already been opened. No author-exact or causal claim is made.", ""]
    return "\n".join(lines)


def run_analysis(config_path: Path) -> dict[str, Any]:
    config = _load_json(config_path)
    manifests: dict[str, dict[str, Any]] = {}
    run_roots: dict[str, Path] = {}
    for name, spec in config["runs"].items():
        run_roots[name] = ROOT / spec["root"]
        manifests[name] = verify_run(run_roots[name], config["source_id"], spec["required_outputs"])
    selection_manifest = manifests["selection"]
    evaluation_manifest = manifests["evaluation"]
    comparison_manifest = manifests["comparison"]
    if evaluation_manifest.get("selection_run_id") != selection_manifest.get("run_id"):
        raise AnalysisError("S40 evaluation references a different selection run")
    if comparison_manifest.get("evaluation_run_id") != evaluation_manifest.get("run_id"):
        raise AnalysisError("S41 comparison references a different evaluation run")
    if sha256_file(run_roots["selection"] / "selection_lock.json") != evaluation_manifest.get("selection_lock_sha256"):
        raise AnalysisError("Evaluation did not use the current selection lock")

    evaluation_rows = _read_csv(run_roots["evaluation"] / "selection_evaluation.csv")
    comparison_rows = _read_csv(run_roots["comparison"] / "method_comparison.csv")
    contrast_rows = _read_csv(run_roots["comparison"] / "paired_fold_contrasts.csv")
    prefix_rows = _read_csv(run_roots["comparison"] / "budget_prefix_sensitivity.csv")
    readiness_rows = _read_csv(run_roots["comparison"] / "sensitivity_readiness.csv")
    class_rows = _read_csv(run_roots["evaluation"] / "severity_evaluation.csv")
    selection_audit = _read_csv(run_roots["selection"] / "selection_audit.csv")
    fp_folds = _read_csv(run_roots["fp_growth"] / "fold_summary.csv")
    regional_folds = _read_csv(run_roots["regional_metrics"] / "fold_summary.csv")
    selection_lock = _load_json(run_roots["selection"] / "selection_lock.json")

    mean_rows = [row for row in comparison_rows if row["fold_id"] == "EQUAL_FOLD_MEAN" and row["method"].startswith("four_method:")]
    mean_retention = {row["method"].split(":", 1)[1]: float(row["retention_fraction_of_k_eff"]) for row in mean_rows}
    primary_contrast = [row for row in contrast_rows if row["comparison_method"] == "four_method:pooled_confidence" and row["fold_id"] != "EQUAL_FOLD_MEAN"]
    contrast_by_fold = {row["fold_id"]: float(row["retention_difference_reference_minus_comparison"]) for row in primary_contrast}
    equal_contrast = next(row for row in contrast_rows if row["comparison_method"] == "four_method:pooled_confidence" and row["fold_id"] == "EQUAL_FOLD_MEAN")
    folds = sorted({row["fold_id"] for row in evaluation_rows})
    if len(folds) != 3 or len(evaluation_rows) != 21 or len(class_rows) != 63:
        raise AnalysisError("Expected three folds, 21 method summaries, and 63 severity summaries")
    primary_retention_by_fold = {}
    fold_population = {}
    for fold in folds:
        subset = {row["method"].split(":", 1)[1]: float(row["retention_fraction_of_k_eff"]) for row in evaluation_rows
                  if row["fold_id"] == fold and row["method"].startswith("four_method:")}
        primary_retention_by_fold[fold] = subset
        fp_row = next(row for row in fp_folds if row["fold_id"] == fold)
        regional_row = next(row for row in regional_folds if row["fold_id"] == fold)
        holdout_row = next(row for row in evaluation_rows if row["fold_id"] == fold)
        fold_population[fold] = {
            "discovery_transactions": int(fp_row["discovery_rows"]),
            "frequent_itemsets": int(fp_row["frequent_itemset_count"]),
            "severity_candidates": int(fp_row["candidate_rule_count"]),
            "primary_pool_candidates": int(selection_lock["folds"][fold]["summary"]["availability"]["stability"]),
            "regional_metric_rows": int(regional_row["discovery_region_metric_rows"]),
            "holdout_transactions": int(holdout_row["n_holdout"]),
        }

    source_token = config["source_id"][:12]
    config_hash = sha256_file(config_path)
    code_hash = sha256_file(Path(__file__))
    run_id = f"analysis-{config['config_id']}-{source_token}-cfg-{config_hash[:10]}-code-{code_hash[:10]}"
    output_root = ROOT / config["output_root"] / run_id
    figure_root = ROOT / config["figure_root"] / run_id
    if output_root.exists() or figure_root.exists():
        raise AnalysisError(f"Refusing to overwrite analysis output: {run_id}")
    output_root.mkdir(parents=True)
    figure_root.mkdir(parents=True)
    report_root = ROOT / config["report_root"]
    report_root.mkdir(parents=True, exist_ok=True)
    report_path = report_root / f"RESULTS_REPORT_{run_id}.md"

    retention_plot_rows = []
    primary_methods = ("stability", "pooled_confidence", "pooled_lift", "confidence_filter_support")
    for fold in folds:
        for method in primary_methods:
            row = next(r for r in evaluation_rows if r["fold_id"] == fold and r["method"] == f"four_method:{method}")
            label_fold = fold.replace("holdout_", "")
            retention_plot_rows.append((f"{label_fold} · {METHOD_LABELS[f'four_method:{method}']}", float(row["retention_fraction_of_k_eff"])))
    render_horizontal_bars("Holdout retention at matched K=25", "Retained selected-rule fraction", retention_plot_rows, figure_root / "retention_by_method.svg")

    shift_rows = []
    for fold in folds:
        for method in primary_methods:
            row = next(r for r in evaluation_rows if r["fold_id"] == fold and r["method"] == f"four_method:{method}")
            label = f"{fold.replace('holdout_', '')} · {METHOD_LABELS[f'four_method:{method}']}"
            for metric, field in (("confidence", "median_absolute_confidence_shift"), ("lift", "median_absolute_lift_shift")):
                if row.get(field) not in (None, "", "null"):
                    shift_rows.append((f"{label} · {metric}", float(row[field])))
    max_shift = max((v for _, v in shift_rows), default=1.0)
    render_horizontal_bars("Median absolute discovery-to-holdout metric shift", "Median absolute shift", shift_rows, figure_root / "metric_shift_by_method.svg", maximum=max(0.1, max_shift * 1.08))
    render_class_heatmap(class_rows, figure_root / "retention_by_severity.svg")
    scatter_count = render_stability_scatter(selection_audit, figure_root / "discovery_stability_evidence.svg")

    runtime_rows = []
    for key, label in (("fp_growth", "Spark FP-Growth, all folds"), ("regional_metrics", "Discovery regional metrics"), ("evaluation", "Locked holdout evaluation")):
        manifest = manifests[key]
        elapsed = manifest.get("elapsed_seconds")
        if elapsed is not None:
            memory = manifest.get("resource_observations", {}).get("mem_available_gib_before_spark")
            runtime_rows.append((label, float(elapsed), float(memory) if memory is not None else None))
    render_runtime(runtime_rows, figure_root / "runtime_and_resources.svg")

    summary = {
        "run_id": run_id,
        "source_id": config["source_id"],
        "selection_run_id": selection_manifest["run_id"],
        "evaluation_run_id": evaluation_manifest["run_id"],
        "comparison_run_id": comparison_manifest["run_id"],
        "verified_runs": {key: manifest["run_id"] for key, manifest in manifests.items()},
        "fold_count": len(folds),
        "method_summary_rows": len(evaluation_rows),
        "severity_summary_rows": len(class_rows),
        "candidate_audit_rows": len(selection_audit),
        "spark_itemset_counts_by_fold": {row["fold_id"]: int(row["frequent_itemset_count"]) for row in fp_folds},
        "severity_candidate_counts_by_fold": {row["fold_id"]: int(row["candidate_rule_count"]) for row in fp_folds},
        "regional_metric_rows_by_fold": {row["fold_id"]: int(row["discovery_region_metric_rows"]) for row in regional_folds},
        "equal_fold_mean_retention": mean_retention,
        "primary_retention_by_fold": primary_retention_by_fold,
        "fold_population_and_candidates": fold_population,
        "stability_minus_pooled_confidence_by_fold": contrast_by_fold,
        "stability_minus_pooled_confidence_equal_fold_mean": float(equal_contrast["retention_difference_reference_minus_comparison"]),
        "budget_prefix_rows": len(prefix_rows),
        "sensitivity_readiness": readiness_rows,
        "eligible_discovery_scatter_points": scatter_count,
        "runtime_seconds": {key: manifests[key].get("elapsed_seconds") for key in manifests},
        "pre_run_available_memory_gib": {key: manifests[key].get("resource_observations", {}).get("mem_available_gib_before_spark") for key in manifests},
        "inference_performed": False,
    }
    _write_json(output_root / "summary.json", summary)
    report_path.write_text(_report_markdown(summary, output_root, figure_root), encoding="utf-8")
    artifact_paths = [output_root / "summary.json", report_path, *sorted(figure_root.glob("*.svg"))]
    output_entries = [{"path": item.relative_to(ROOT).as_posix(), "size_bytes": item.stat().st_size, "sha256": sha256_file(item)} for item in artifact_paths]
    manifest = {
        "run_id": run_id,
        "status": "PASS",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "source_id": config["source_id"],
        "config_sha256": config_hash,
        "code_sha256": code_hash,
        "verified_input_runs": summary["verified_runs"],
        "input_manifest_sha256": {key: sha256_file(run_roots[key] / "run_manifest.json") for key in run_roots},
        "inference_performed": False,
        "svg_count": len(list(figure_root.glob("*.svg"))),
        "outputs": output_entries,
    }
    _write_json(output_root / "run_manifest.json", manifest)
    return {"run_id": run_id, "output_dir": str(output_root), "figure_dir": str(figure_root), "report_path": str(report_path), "status": "PASS", "figure_count": manifest["svg_count"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "stability_aware_extension/configs/analysis_v1.json")
    args = parser.parse_args(argv)
    try:
        result = run_analysis(args.config)
    except Exception as exc:
        print(f"STATUS=FAIL\nERROR={type(exc).__name__}: {exc}", file=sys.stderr)
        return 2
    print(f"STATUS={result['status']}")
    print(f"RUN_ID={result['run_id']}")
    print(f"OUTPUT_DIR={result['output_dir']}")
    print(f"FIGURE_DIR={result['figure_dir']}")
    print(f"REPORT_PATH={result['report_path']}")
    print(f"SVG_COUNT={result['figure_count']}")
    print("INFERENCE=NOT_RUN")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
