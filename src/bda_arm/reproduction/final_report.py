"""Build a fingerprint-checked final report from completed paper-reproduction artifacts.

This module summarizes existing outputs only. It never reruns mining or writes to source data.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

import matplotlib.pyplot as plt
import numpy as np

from bda_arm.shared.artifacts import verify_manifest_sources

ROOT = Path(__file__).resolve().parents[3]
SOURCE_ID = "c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45"
STEP11_ID = f"source-{SOURCE_ID}__paper-independent-identity-categories-v1-0dab0e14-e35791df-79e4fe83"
STEP12_ID = f"source-{SOURCE_ID}__paper-reconstruction-v1-bda-step12__af4da722bc4d"
STEP13_ID = "paper-grid-af4da722bc4d-7fae795de76c"
STEP14_ID = "balanced-sensitivity-c68682b184b2bc92-2b9cf960b11b"
PROVINCES = ("BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA")
CLASSES = ("FATAL", "MAJOR", "MINOR")


def read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"Refusing to write an empty report table: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def verify_index(entries: list[dict[str, Any]]) -> dict[str, Any]:
    mismatches = []
    for item in entries:
        path = ROOT / item["path"]
        if not path.is_file():
            mismatches.append({"path": item["path"], "problem": "missing"})
            continue
        actual_size = path.stat().st_size
        actual_hash = sha256(path)
        if actual_size != item["size_bytes"] or actual_hash != item["sha256"]:
            mismatches.append({"path": item["path"], "problem": "fingerprint_mismatch"})
    return {"indexed_files": len(entries), "mismatch_count": len(mismatches), "mismatches": mismatches}


def grid_completion(completed: int, planned: int, incomplete: int) -> dict[str, int | bool]:
    return {
        "completed": completed,
        "planned": planned,
        "incomplete": incomplete,
        "complete": completed == planned and incomplete == 0,
    }


def verify_step11(step11: dict[str, Any]) -> dict[str, Any]:
    entries: list[dict[str, Any]] = []
    for family, files in step11["data_files"].items():
        base = Path(step11["outputs"]["transactions" if family == "transactions" else family])
        for item in files:
            entries.append({**item, "path": (base / item["path"]).as_posix()})
    for item in step11["result_files"]:
        entries.append({**item, "path": (Path(step11["outputs"]["results"]) / item["path"]).as_posix()})
    for item in step11["visualization_files"]:
        entries.append({**item, "path": (Path(step11["outputs"]["visualizations"]) / item["path"]).as_posix()})
    return verify_index(entries)


def data_paths() -> dict[str, Path]:
    return {
        "source_manifest": ROOT / "artifacts/manifests/raw_sources.json",
        "profile": ROOT / "results/dataset_profile" / SOURCE_ID,
        "step11_manifest": ROOT / "artifacts/manifests" / f"paper_input_{STEP11_ID}.json",
        "step12_manifest": ROOT / "artifacts/manifests" / f"paper_run_{STEP12_ID}.json",
        "step13_manifest": ROOT / "artifacts/manifests" / f"paper_grid_{STEP13_ID}.json",
        "step14_manifest": ROOT / "artifacts/manifests" / f"balanced_sensitivity_{STEP14_ID}.json",
        "step11_results": ROOT / "results/paper_preprocessing" / STEP11_ID,
        "step12_results": ROOT / "results/paper_reproduction" / STEP12_ID,
        "step13_results": ROOT / "results/paper_reproduction" / STEP13_ID,
        "step14_results": ROOT / "results/paper_reproduction/balanced_sensitivity" / STEP14_ID,
    }


def indexed_outputs(manifest: dict[str, Any], include_primary_rules: bool = False) -> list[dict[str, Any]]:
    entries = list(manifest.get("aggregate_outputs", []))
    for province_run in manifest.get("province_runs", {}).values():
        entries.extend(province_run.get("outputs", []))
        summary_path = province_run.get("summary_path")
        summary_hash = province_run.get("summary_sha256")
        if summary_path and summary_hash:
            path = ROOT / summary_path
            entries.append({"path": summary_path, "sha256": summary_hash, "size_bytes": path.stat().st_size if path.is_file() else -1})
    if include_primary_rules:
        entries.extend(manifest.get("primary_rule_outputs", []))
    return entries


def build_report() -> tuple[Path, Path, dict[str, Any]]:
    paths = data_paths()
    manifests = {name: read_json(paths[f"{name}_manifest"]) for name in ("step11", "step12", "step13", "step14")}
    source_manifest = read_json(paths["source_manifest"])
    verify_manifest_sources(source_manifest)
    if source_manifest["source_id"] != SOURCE_ID:
        raise ValueError("Raw source manifest does not match the expected source ID")
    if manifests["step14"]["run_id"] != STEP14_ID or manifests["step14"]["run_status"] != "ALL_PROVINCES_COMPLETE":
        raise ValueError("STEP-14 final run manifest is not complete")
    step14_grid = grid_completion(manifests["step14"]["completed_grid_cells"], manifests["step14"]["planned_grid_cells"], manifests["step14"]["incomplete_grid_cells"])
    if not step14_grid["complete"] or step14_grid["planned"] != 480:
        raise ValueError("STEP-14 grid completion totals do not match its declared plan")
    step13_grid = grid_completion(manifests["step13"]["completed_cells"], manifests["step13"]["planned_total_cells_with_V6_V9"], manifests["step13"]["incomplete_cells"])
    if manifests["step13"]["run_id"] != STEP13_ID or not step13_grid["complete"] or step13_grid["planned"] != 240:
        raise ValueError("STEP-13 final run grid is incomplete or unexpected")
    checks = {
        "raw_source_manifest": "PASS",
        "step11_output_index": verify_step11(manifests["step11"]),
        "step12_output_index": verify_index(indexed_outputs(manifests["step12"])),
        "step13_output_index": verify_index(indexed_outputs(manifests["step13"], include_primary_rules=True)),
        "step14_output_index": verify_index(manifests["step14"].get("output_hashes", [])),
        "step13_grid": step13_grid,
        "step14_grid": step14_grid,
    }
    for key in ("step11_output_index", "step12_output_index", "step13_output_index", "step14_output_index"):
        if checks[key]["mismatch_count"]:
            raise ValueError(f"Artifact integrity failure in {key}: {checks[key]['mismatches'][:3]}")

    annual = read_csv(paths["profile"] / "yearly_profile.csv")
    columns = read_csv(paths["profile"] / "column_profile.csv")
    audit = read_json(paths["step12_results"] / "input_audit.json")
    step11_summary = read_json(paths["step11_results"] / "preprocessing_summary.json")
    ros_balance = read_csv(paths["step14_results"] / "class_balance_comparison.csv")
    ros_rules = read_csv(paths["step14_results"] / "rule_count_comparison.csv")
    ros_fig4 = read_csv(paths["step14_results"] / "figure4_comparison.csv")
    step13_grid = read_csv(paths["step13_results"] / "threshold_grid_counts.csv")
    step13_published = read_csv(paths["step13_results"] / "published_rule_count_comparison.csv")
    step13_t4 = read_csv(paths["step13_results"] / "table_iv_candidate_comparison.csv")
    step13_fig4 = read_csv(paths["step13_results"] / "figure4_published_comparison.csv")
    step13_examples = read_csv(paths["step13_results"] / "published_example_rules_comparison.csv")
    step11_person = read_csv(paths["step11_results"] / "table_i_person_count_comparison.csv")
    row_counts = manifests["step11"]["row_counts"]

    result_id = f"{SOURCE_ID[:12]}-{STEP13_ID.split('-')[-1]}-{STEP14_ID.split('-')[-1]}-v3"
    result_dir = ROOT / "results/paper_reproduction/final_report" / result_id
    figure_dir = ROOT / "visualizations/paper_reproduction/final_report" / result_id
    if result_dir.exists() != figure_dir.exists():
        raise FileExistsError(f"Incomplete output directory pair for final report version: {result_id}")
    if result_dir.exists() and (result_dir / "final_report_manifest.json").exists():
        raise FileExistsError(f"Refusing to overwrite a completed final report version: {result_id}")
    result_dir.mkdir(parents=True, exist_ok=True)
    figure_dir.mkdir(parents=True, exist_ok=True)

    annual_rows = [{**row, "published_national_records": 129033, "claim": "local parsed source records; national historical snapshot equivalence unresolved"} for row in annual]
    write_csv(result_dir / "annual_source_profile.csv", annual_rows)
    missing_rows = [{**row, "missing_fraction": int(row["missing_or_empty_count"]) / max(1, int(row["missing_or_empty_count"]) + int(row["nonempty_count"]))} for row in columns]
    write_csv(result_dir / "source_column_missingness.csv", missing_rows)
    exclusion_rows = [{"reason": row["eligibility_reason"], "record_count": row["count"], "partition_type": "mutually exclusive first-applicable"} for row in audit["mutually_exclusive_eligibility_partition"]]
    write_csv(result_dir / "mining_population_accounting.csv", exclusion_rows)
    class_rows = [{**row, "unit": "local source-record severity label", "published_table_i_unit": "affected persons; not directly comparable"} for row in audit["province_class_counts"]]
    write_csv(result_dir / "local_provincial_class_counts.csv", class_rows)
    write_csv(result_dir / "table_i_person_comparison.csv", step11_person)
    write_csv(result_dir / "table_iii_ros_comparison.csv", ros_balance)
    write_csv(result_dir / "table_iv_candidate_comparison.csv", step13_t4)
    write_csv(result_dir / "figure4_point_comparison.csv", step13_fig4)
    write_csv(result_dir / "published_rule_count_comparison.csv", step13_published)
    write_csv(result_dir / "published_example_rules_comparison.csv", step13_examples)
    write_csv(result_dir / "ros_rule_count_comparison.csv", ros_rules)
    write_csv(result_dir / "ros_figure4_comparison.csv", ros_fig4)
    write_csv(result_dir / "unresampled_threshold_grid.csv", step13_grid)

    # SMOTE diagnostics are recomputed from the existing diagnostic arrays only.
    smote_rows = []
    smote_root = ROOT / "data/paper_balanced" / STEP12_ID
    for province in PROVINCES:
        f = smote_root / province / "smote_tomek_diagnostic_only.npz"
        with np.load(f, allow_pickle=False) as arrays:
            x = arrays["X_after_tomek"]
            fractional = ~np.isclose(x, 0.0) & ~np.isclose(x, 1.0)
            smote_rows.append({"province": province, "rows": int(x.shape[0]), "features": int(x.shape[1]), "fractional_cells": int(fractional.sum()), "rows_with_fractional_cells": int(fractional.any(axis=1).sum()), "status": "diagnostic only; invalid for binary transactions"})
    write_csv(result_dir / "smote_fractional_diagnostics.csv", smote_rows)

    paper_i = [
        {"province": "BANGKOK", "severity": "FATAL", "paper_table": "I", "paper_count": 208, "paper_unit": "individuals", "local_count": 190, "local_unit": "source records", "comparison": "not like-for-like"},
        {"province": "BANGKOK", "severity": "MAJOR", "paper_table": "I", "paper_count": 255, "paper_unit": "individuals", "local_count": 216, "local_unit": "source records", "comparison": "not like-for-like"},
        {"province": "BANGKOK", "severity": "MINOR", "paper_table": "I", "paper_count": 11207, "paper_unit": "individuals", "local_count": 9790, "local_unit": "source records", "comparison": "not like-for-like"},
        {"province": "CHONBURI", "severity": "FATAL", "paper_table": "I", "paper_count": 292, "paper_unit": "individuals", "local_count": 254, "local_unit": "source records", "comparison": "not like-for-like"},
        {"province": "CHONBURI", "severity": "MAJOR", "paper_table": "I", "paper_count": 266, "paper_unit": "individuals", "local_count": 233, "local_unit": "source records", "comparison": "not like-for-like"},
        {"province": "CHONBURI", "severity": "MINOR", "paper_table": "I", "paper_count": 6344, "paper_unit": "individuals", "local_count": 5391, "local_unit": "source records", "comparison": "not like-for-like"},
        {"province": "NAKHON_RATCHASIMA", "severity": "FATAL", "paper_table": "I", "paper_count": 549, "paper_unit": "individuals", "local_count": 441, "local_unit": "source records", "comparison": "not like-for-like"},
        {"province": "NAKHON_RATCHASIMA", "severity": "MAJOR", "paper_table": "I", "paper_count": 312, "paper_unit": "individuals", "local_count": 260, "local_unit": "source records", "comparison": "not like-for-like"},
        {"province": "NAKHON_RATCHASIMA", "severity": "MINOR", "paper_table": "I", "paper_count": 4604, "paper_unit": "individuals", "local_count": 3857, "local_unit": "source records", "comparison": "not like-for-like"},
    ]
    write_csv(result_dir / "table_i_record_person_numeric_reference.csv", paper_i)

    plt.rcParams.update({"font.size": 10, "axes.titlesize": 12, "axes.labelsize": 10, "figure.dpi": 140, "savefig.dpi": 220})
    def save(fig: plt.Figure, name: str, caption: str, *, tight_layout: bool = True) -> None:
        if tight_layout:
            fig.tight_layout()
        fig.savefig(figure_dir / f"{name}.png", bbox_inches="tight")
        fig.savefig(figure_dir / f"{name}.svg", bbox_inches="tight")
        plt.close(fig)
        (figure_dir / f"{name}.caption.txt").write_text(caption + "\n", encoding="utf-8")

    years = [int(r["year"]) for r in annual]
    counts = [int(r["parsed_data_record_count"]) for r in annual]
    fig, ax = plt.subplots(figsize=(8, 4.3)); ax.bar(years, counts, color="#2878B5"); ax.axhline(129033, color="#C44E52", linestyle="--", label="Paper national total: 129,033")
    ax.set(title="Parsed TRAMS source records by file year", xlabel="CSV year", ylabel="Parsed data records (rows)"); ax.legend(frameon=False); ax.grid(axis="y", alpha=.2)
    save(fig, "annual_source_records", "Local parsed row counts per annual CSV; dashed line is the paper's reported national total and does not imply snapshot equivalence.")

    fig, ax = plt.subplots(figsize=(9, 5))
    miss = sorted(columns, key=lambda r: int(r["missing_or_empty_count"]), reverse=True)[:12]
    labels = [f"{r['year']} · source field #{int(r['column_position_zero_based']) + 1}" for r in miss][::-1]
    vals = [int(r["missing_or_empty_count"]) for r in miss][::-1]
    ax.barh(labels, vals, color="#55A868"); ax.set(title="Highest observed empty-field counts", xlabel="Empty or missing cells (count)", ylabel="Source year and original column")
    ax.grid(axis="x", alpha=.2); save(fig, "source_missingness_top_fields", "Counts are parser-observed empty values; absent schema columns are recorded separately. The 2019 fully empty rows are included in observed counts.")

    fig, ax = plt.subplots(figsize=(8, 4.5)); reasons = [r["reason"].replace("_", " ") for r in exclusion_rows]; vals = [int(r["record_count"]) for r in exclusion_rows]
    colors = ["#4C72B0", "#DD8452", "#55A868", "#C44E52"]
    ax.barh(reasons[::-1], vals[::-1], color=colors[::-1]); ax.set(title="Frozen mining-eligibility accounting", xlabel="Selected source records", ylabel="Exclusive first-applicable outcome")
    ax.grid(axis="x", alpha=.2); save(fig, "mining_population_accounting", "Counts partition 23,862 selected provincial source records into eligible records and exclusive first-applicable exclusion categories; overlapping quality flags are not shown.")

    fig, ax = plt.subplots(figsize=(8.5, 4.8)); x=np.arange(len(PROVINCES)); width=.23
    for i, severity in enumerate(CLASSES):
        vals=[int(next(r["count"] for r in class_rows if r["region"]==province and r["y"]==severity)) for province in PROVINCES]
        ax.bar(x+(i-1)*width, vals, width, label=severity)
    ax.set_xticks(x, [p.replace("_", " ").title() for p in PROVINCES]); ax.set(title="Local severity labels in eligible source records", xlabel="Province", ylabel="Source records (events not verified as paper unit)"); ax.legend(frameon=False); ax.grid(axis="y", alpha=.2)
    save(fig, "local_provincial_severity_records", "Local event/source-record class counts from the frozen eligible population; not a direct reproduction of Table I affected-person counts.")

    fig, ax = plt.subplots(figsize=(8.5, 4.8)); x=np.arange(len(PROVINCES)); width=.34
    frac=[int(r["fractional_cells"]) for r in smote_rows]; badrows=[int(r["rows_with_fractional_cells"]) for r in smote_rows]
    ax.bar(x-width/2, frac, width, label="Fractional feature cells", color="#C44E52"); ax.bar(x+width/2, badrows, width, label="Rows containing fractional values", color="#8172B2")
    ax.set_xticks(x,[p.replace("_"," ").title() for p in PROVINCES]); ax.set(title="SMOTE-Tomek diagnostic: categorical validity failures", xlabel="Province", ylabel="Count (different units by series)"); ax.legend(frameon=False); ax.grid(axis="y",alpha=.2)
    save(fig,"smote_categorical_validity","Existing diagnostic arrays contain nonbinary fractional feature values; cell and row counts use different units. These arrays were excluded from rule mining.")

    fig, axes=plt.subplots(1,2,figsize=(11,4.6),sharey=False)
    for ax, branch in zip(axes,("FROZEN_GATE_BASELINE","UNAMBIGUOUS_MDY_RECOVERY")):
        subset=[r for r in ros_balance if r["branch"]==branch]
        positions=np.arange(len(PROVINCES)); width=.23
        for i,severity in enumerate(CLASSES):
            rows=[next(r for r in subset if r["province"]==p and r["severity"]==severity) for p in PROVINCES]
            ax.bar(positions+(i-1)*width,[int(r["source_event_count_before_ros"]) for r in rows],width,label=f"{severity} before" if ax is axes[0] else None,color=["#4C72B0","#DD8452","#55A868"][i])
        ax.set_xticks(positions,[p.replace("_"," ").title() for p in PROVINCES],rotation=18); ax.set_title(branch.replace("_"," ").title()); ax.set_ylabel("Source records before RandomOverSampler"); ax.grid(axis="y",alpha=.2)
    axes[0].legend(frameon=False,fontsize=8); fig.suptitle("Class populations before balancing (ROS branches)")
    save(fig,"ros_source_class_populations","Counts are source-record labels before ROS in each separately defined population. ROS balances class counts by duplicating rows; it is not the authors' SMOTE-Tomek method.")

    agg={}
    for row in ros_rules:
        key=(row["branch"],row["province"])
        agg.setdefault(key,{"raw":0,"lift":0,"pruned":0})
        agg[key]["raw"]+=int(row["ros_raw_after_support_confidence"]); agg[key]["lift"]+=int(row["ros_after_lift"]); agg[key]["pruned"]+=int(row["ros_after_F09"])
    baseline=[]
    for row in step13_published:
        if row.get("target_variant")=="Results_section" or row.get("source_section")=="Results section": baseline.append(row)
    totals={"Unresampled baseline":{"raw":57769,"lift":48458,"pruned":33365}}
    for branch,label in (("FROZEN_GATE_BASELINE","Frozen-gate ROS"),("UNAMBIGUOUS_MDY_RECOVERY","M/D recovery + ROS")):
        totals[label]={stage:sum(v[stage] for (b,_),v in agg.items() if b==branch) for stage in ("raw","lift","pruned")}
    fig,ax=plt.subplots(figsize=(9,4.8)); x=np.arange(3); width=.24
    for i,(label,values) in enumerate(totals.items()): ax.bar(x+(i-1)*width,[values[k] for k in ("raw","lift","pruned")],width,label=label)
    ax.set_xticks(x,["Raw after support/confidence","After lift > 1","After F09 pruning"],rotation=12); ax.set(title="Default operating-point rule rows by independent population",ylabel="Rule rows across three provinces"); ax.legend(frameon=False,fontsize=8); ax.grid(axis="y",alpha=.2)
    save(fig,"rule_count_branch_comparison","Rule-row totals at support 0.01/confidence 0.4. Populations, balancing methods and parser policies differ; these are sensitivity comparisons, not author-equivalent estimates.")

    fig,axes=plt.subplots(1,3,figsize=(12,4.2),sharey=True)
    primary=[r for r in step13_grid if r["variant"]=="primary_compound_f09" and r["status"]=="COMPLETE"]
    for ax,province in zip(axes,PROVINCES):
        cells=[r for r in primary if r["province"]==province]
        supports=sorted({float(r["support"]) for r in cells}); confidences=sorted({float(r["confidence"]) for r in cells})
        matrix=np.array([[int(next(r["pruned_rule_count"] for r in cells if float(r["support"])==s and float(r["confidence"])==c)) for c in confidences] for s in supports])
        image=ax.imshow(matrix,aspect="auto",cmap="Blues"); ax.set_xticks(range(4),[f"{c:.1f}" for c in confidences]); ax.set_yticks(range(4),[f"{s:.2f}" for s in supports]); ax.set_title(province.replace("_"," ").title()); ax.set_xlabel("Minimum confidence")
    axes[0].set_ylabel("Minimum support"); fig.suptitle("Unresampled baseline: F09-pruned rule count grid")
    fig.subplots_adjust(left=.08,right=.90,bottom=.17,top=.83,wspace=.22)
    color_axis=fig.add_axes([.925,.20,.018,.58]); fig.colorbar(image,cax=color_axis,label="Pruned rule rows")
    save(fig,"baseline_threshold_grid_heatmap","Each cell is a completed STEP-13 unresampled baseline count for inclusive support/confidence thresholds, strict lift >1, compound RHS and F09 pruning.",tight_layout=False)

    paper_targets=[460,279,205,73,189,146,109,33,82,53,42,6,70,41,30,3]
    local=[int(r["local_raw_before_lift"]) for r in step13_fig4 if r.get("province")=="CHONBURI" and r.get("severity")=="FATAL" and r.get("variant")=="primary_compound_f09"]
    if len(local)!=16: raise ValueError(f"Expected 16 primary Figure 4 comparison points; found {len(local)}")
    labels=[f"{s:.2f}/{c:.1f}" for s in (.01,.02,.03,.04) for c in (.4,.5,.6,.7)]
    fig,ax=plt.subplots(figsize=(11,4.8)); pos=np.arange(16); width=.38
    ax.bar(pos-width/2,paper_targets,width,label="Paper Figure 4 targets",color="#C44E52"); ax.bar(pos+width/2,local,width,label="Local baseline raw candidates",color="#4C72B0")
    ax.set_xticks(pos,labels,rotation=55); ax.set(title="Figure 4 numeric comparison: Chonburi fatal-rule candidates",xlabel="Support / confidence",ylabel="Count (paper and local counting semantics unresolved)"); ax.legend(frameon=False); ax.grid(axis="y",alpha=.2)
    save(fig,"figure4_published_vs_local_numeric","Paper point labels are reproduced from the visually verified Figure 4; local bars are raw independent baseline candidates. Table IV/Figure 4 counting unit and author mappings remain unresolved; no equivalence is implied.")

    metadata={"report_version":1,"source_id":SOURCE_ID,"step11_artifact_id":STEP11_ID,"step12_run_id":STEP12_ID,"step13_run_id":STEP13_ID,"step14_run_id":STEP14_ID,"step13_grid_cells":240,"step14_grid_cells":480,"integrity_checks":checks,"row_counts":row_counts,"outputs":[],"claim_status":"independent reconstruction; author-exact reproduction blocked"}
    for path in sorted(result_dir.iterdir()):
        metadata["outputs"].append({"path":path.relative_to(ROOT).as_posix(),"size_bytes":path.stat().st_size,"sha256":sha256(path)})
    for path in sorted(figure_dir.iterdir()):
        if path.suffix in {".png",".svg"}:
            metadata["outputs"].append({"path":path.relative_to(ROOT).as_posix(),"size_bytes":path.stat().st_size,"sha256":sha256(path)})
    (result_dir / "final_report_manifest.json").write_text(json.dumps(metadata,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    return result_dir, figure_dir, metadata


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    result_dir,figure_dir,metadata=build_report()
    print(json.dumps({"results":result_dir.relative_to(ROOT).as_posix(),"figures":figure_dir.relative_to(ROOT).as_posix(),"indexed_outputs":len(metadata["outputs"]),"status":metadata["claim_status"]},indent=2))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
