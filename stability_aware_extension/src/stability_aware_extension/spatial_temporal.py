"""Owner-executed spatial × temporal stability classification for locked rules.

This module joins only verified compact results. It does not remine candidates,
rerun Experiment A/B, or represent the 2025 full-year and 2026 Jan-Oct metrics
as a matched temporal comparison. Temporal states remain insufficient until a
valid matched-window metric artifact is authorized and available.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import shutil
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from stability_aware_extension.spark_mining import canonical_rule_id, sha256_file  # noqa: E402
from stability_aware_extension.temporal_2025 import TemporalValidationError, _json  # noqa: E402

QUADRANTS = (
    "REGIONALLY_STABLE_TEMPORALLY_STABLE",
    "REGIONALLY_STABLE_TEMPORALLY_UNSTABLE",
    "REGIONALLY_UNSTABLE_TEMPORALLY_STABLE",
    "REGIONALLY_UNSTABLE_TEMPORALLY_UNSTABLE",
)
CLASS_BUCKETS = QUADRANTS + ("INSUFFICIENT_EVIDENCE",)
SEVERITIES = ("FATAL", "MAJOR", "MINOR")


class SpatialTemporalError(RuntimeError):
    """Raised when a source artifact or classification invariant fails."""


def _read_csv(path: Path) -> list[dict[str, str]]:
    try:
        with path.open(encoding="utf-8", newline="") as stream:
            return list(csv.DictReader(stream))
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        raise SpatialTemporalError(f"Cannot read CSV {path}: {exc}") from exc


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows({key: "" if value is None else value for key, value in row.items()} for row in rows)


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _verify_run(root: Path, expected_run_id: str, expected_manifest_sha256: str) -> dict[str, Any]:
    path = root / "run_manifest.json"
    manifest = _json(path)
    if sha256_file(path) != expected_manifest_sha256:
        raise SpatialTemporalError(f"Run manifest hash mismatch for {expected_run_id}")
    if manifest.get("status") != "PASS" or manifest.get("run_id") != expected_run_id:
        raise SpatialTemporalError(f"Input run is not the pinned PASS run: {expected_run_id}")
    for entry in manifest.get("outputs", []):
        artifact = root / entry["path"]
        if not artifact.is_file() or artifact.stat().st_size != entry["size_bytes"] or sha256_file(artifact) != entry["sha256"]:
            raise SpatialTemporalError(f"Input output hash/size mismatch: {expected_run_id}/{entry['path']}")
    if not manifest.get("outputs"):
        raise SpatialTemporalError(f"Input manifest has no indexed outputs: {expected_run_id}")
    return manifest


def _close(actual: float, expected: float, label: str) -> None:
    if not math.isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-12):
        raise SpatialTemporalError(f"Metric mismatch for {label}: stored={actual}, recomputed={expected}")


def classify_spatial(regional_rows: list[dict[str, Any]], policy: dict[str, Any]) -> dict[str, Any]:
    required = int(policy["regions_required"])
    if len(regional_rows) != required or len({row["region"] for row in regional_rows}) != required:
        return {"state": "INSUFFICIENT_EVIDENCE", "reason": "missing_or_duplicate_region_metrics",
                "confidence_range": None, "min_lift": None, "evidence_regions": len(regional_rows)}
    confidences=[]; lifts=[]
    for row in regional_rows:
        n, a, y, j = (int(row[key]) for key in ("n_region", "antecedent_count", "consequent_count", "joint_count"))
        if n <= 0 or not 0 <= j <= min(a, y) or max(0, a + y - n) > j:
            return {"state": "INSUFFICIENT_EVIDENCE", "reason": "invalid_contingency_counts",
                    "confidence_range": None, "min_lift": None, "evidence_regions": required}
        if a == 0 or y == 0:
            return {"state": "INSUFFICIENT_EVIDENCE", "reason": "undefined_confidence_or_lift",
                    "confidence_range": None, "min_lift": None, "evidence_regions": required}
        support=j/n; confidence=j/a; lift=j*n/(a*y)
        _close(float(row["support"]),support,f"{row['region']}/support")
        _close(float(row["confidence"]),confidence,f"{row['region']}/confidence")
        _close(float(row["lift"]),lift,f"{row['region']}/lift")
        enough=(a>=int(policy["min_antecedent_count_per_region"])
                and j>=int(policy["min_joint_count_per_region"])
                and j*int(policy["min_support_denominator"])>=n*int(policy["min_support_numerator"]))
        if not enough:
            return {"state": "INSUFFICIENT_EVIDENCE", "reason": "regional_evidence_floor_not_met",
                    "confidence_range": None, "min_lift": None, "evidence_regions": required}
        confidences.append(confidence); lifts.append(lift)
    confidence_range=max(confidences)-min(confidences); min_lift=min(lifts)
    threshold=float(policy["confidence_range_max_inclusive"])
    if confidence_range <= threshold and min_lift > 1.0:
        state="STABLE"; reason="confidence_range_within_tolerance_and_lift_above_one_in_all_regions"
    else:
        state="UNSTABLE"
        reasons=[]
        if confidence_range > threshold: reasons.append("confidence_range_exceeds_tolerance")
        if min_lift <= 1.0: reasons.append("lift_not_above_one_in_every_region")
        reason=";".join(reasons)
    return {"state":state,"reason":reason,"confidence_range":confidence_range,"min_lift":min_lift,"evidence_regions":required}


def assemble_spatial_rows(discovery_rows: list[dict[str, Any]], holdout_row: dict[str, Any] | None, holdout_region: str) -> list[dict[str, Any]]:
    """Join the two discovery-region metrics with the separate held-out metric."""
    expected_discovery={"BANGKOK","CHONBURI","NAKHON_RATCHASIMA"}-{holdout_region}
    observed={row["region"] for row in discovery_rows}
    if len(observed)!=len(discovery_rows) or not observed.issubset(expected_discovery):
        raise SpatialTemporalError("Regional discovery evidence has duplicate regions or includes the held-out province")
    combined=list(discovery_rows)
    if holdout_row is not None:
        if holdout_row.get("holdout_region")!=holdout_region:
            raise SpatialTemporalError("Historical holdout row names a different held-out region")
        combined.append({"region":holdout_region,"n_region":holdout_row["n_holdout"],
                         "antecedent_count":holdout_row["antecedent_count"],
                         "consequent_count":holdout_row["consequent_count"],"joint_count":holdout_row["joint_count"],
                         "support":holdout_row["support"],"confidence":holdout_row["confidence"],"lift":holdout_row["lift"]})
    return combined


def temporal_axis_decision(coverage_2025: str, coverage_2026: str, matched_window_metrics_available: bool) -> tuple[str, str]:
    if not matched_window_metrics_available:
        return "INSUFFICIENT_EVIDENCE", "matched_window_rule_metrics_not_available; no A/B rescoring authorized"
    if coverage_2025 != coverage_2026:
        return "INSUFFICIENT_EVIDENCE", "temporal_coverage_windows_do_not_match"
    return "INSUFFICIENT_EVIDENCE", "three_period_common_window_evidence_not_supplied"


def _metrics_by_key(rows: list[dict[str, str]], fold_key: str = "fold_id") -> dict[tuple[str, str], dict[str, str]]:
    result={}
    for row in rows:
        key=(row[fold_key],row["rule_id"])
        if key in result:
            raise SpatialTemporalError(f"Duplicate fold/rule metrics key: {key}")
        result[key]=row
    return result


def run(config_path: Path | str | None = None) -> dict[str, Any]:
    config_path=Path(config_path or ROOT/"stability_aware_extension/configs/spatial_temporal_v1.json")
    config=_json(config_path)
    roots={key:ROOT/value for key,value in config["inputs"].items() if key.endswith("_root")}
    manifests={
        "selection":_verify_run(roots["selection_root"],config["inputs"]["selection_run_id"],config["inputs"]["selection_manifest_sha256"]),
        "regional":_verify_run(roots["regional_metrics_root"],config["inputs"]["regional_metrics_run_id"],config["inputs"]["regional_metrics_manifest_sha256"]),
        "historical":_verify_run(roots["historical_evaluation_root"],config["inputs"]["historical_evaluation_run_id"],config["inputs"]["historical_evaluation_manifest_sha256"]),
        "2025":_verify_run(roots["temporal_2025_root"],config["inputs"]["temporal_2025_run_id"],config["inputs"]["temporal_2025_manifest_sha256"]),
        "2026":_verify_run(roots["temporal_2026_root"],config["inputs"]["temporal_2026_run_id"],config["inputs"]["temporal_2026_manifest_sha256"]),
    }
    for key in ("selection", "regional", "historical", "2026"):
        manifest=manifests[key]
        if manifest.get("source_id")!=config["source_id"] or manifest.get("step11_artifact_id")!=config["step11_artifact_id"]:
            raise SpatialTemporalError(f"Source/STEP-11 lineage mismatch in {key} manifest")
    if manifests["2025"].get("historical_source_id")!=config["source_id"] or manifests["2025"].get("step11_artifact_id")!=config["step11_artifact_id"]:
        raise SpatialTemporalError("Source/STEP-11 lineage mismatch in 2025 manifest")
    for key in ("historical", "2025", "2026"):
        if manifests[key].get("selection_run_id")!=config["inputs"]["selection_run_id"] or manifests[key].get("selection_lock_sha256")!=config["inputs"]["selection_lock_sha256"]:
            raise SpatialTemporalError(f"Frozen selection/lock linkage mismatch in {key} manifest")
    if manifests["2026"].get("coverage",{}).get("label") != "PARTIAL_YTD_JAN_OCT_2026":
        raise SpatialTemporalError("Pinned 2026 artifact is not labeled PARTIAL_YTD_JAN_OCT_2026")
    if manifests["2026"].get("prospective_claim") != "NOT_VERIFIED_ACQUISITION_AND_CUTOFF_UNKNOWN":
        raise SpatialTemporalError("2026 prospective limitation is absent or altered")
    if manifests["2026"].get("selection_lock_sha256") != config["inputs"]["selection_lock_sha256"]:
        raise SpatialTemporalError("2026 lock linkage differs from primary lock")
    cmp_rows=_read_csv(roots["temporal_2026_root"]/"cross_temporal_2025_2026.csv")
    if not cmp_rows or {row.get("comparison_window_status") for row in cmp_rows}!={"NOT_COMPARABLE_2025_FULL_YEAR_VS_2026_JAN_OCT"}:
        raise SpatialTemporalError("2025/2026 window mismatch is not explicitly retained in B results")

    lock=json.loads((roots["selection_root"] / "selection_lock.json").read_text(encoding="utf-8"))
    if lock.get("run_id") != config["inputs"]["selection_run_id"] or lock.get("source_id") != config["source_id"] or lock.get("step11_artifact_id") != config["step11_artifact_id"]:
        raise SpatialTemporalError("Primary selection lock lineage mismatch")
    methods_by_rule: dict[tuple[str,str],set[str]]=defaultdict(set)
    selected=set()
    for fold_id,fold in lock.get("folds",{}).items():
        if fold_id not in config["folds"]:
            raise SpatialTemporalError(f"Unexpected selection fold {fold_id}")
        group=fold.get("four_method_selected_rule_ids")
        if not isinstance(group,dict) or len(group)!=4:
            raise SpatialTemporalError(f"Primary four-method selection group missing/invalid for {fold_id}")
        for method,rule_ids in group.items():
            expected_k=int(fold.get("summary",{}).get("k_eff_four_methods",-1))
            if len(rule_ids)!=expected_k or len(set(rule_ids))!=len(rule_ids):
                raise SpatialTemporalError(f"Locked rule count/uniqueness failure for {fold_id}/{method}")
            for rid in rule_ids:
                methods_by_rule[(fold_id,rid)].add(method); selected.add((fold_id,rid))
    if set(lock.get("folds",{}))!=set(config["folds"]):
        raise SpatialTemporalError("Primary selection lock must contain exactly the three expected folds")

    selection_audit=_read_csv(roots["selection_root"]/"selection_audit.csv")
    audit={(row["fold_id"],row["rule_id"]):row for row in selection_audit}
    if len(audit)!=len(selection_audit):
        raise SpatialTemporalError("Selection audit contains duplicate fold/rule keys")
    regional=_read_csv(roots["regional_metrics_root"]/"regional_metrics.csv")
    regional_map={}
    for row in regional:
        if row.get("source_id")!=config["source_id"] or row.get("step11_artifact_id")!=config["step11_artifact_id"]:
            raise SpatialTemporalError("Regional metrics contain unexpected provenance")
        key=(row["fold_id"],row["rule_id"],row["region"])
        if key in regional_map: raise SpatialTemporalError(f"Duplicate regional metric key {key}")
        regional_map[key]=row
    regional_by_key=defaultdict(list)
    for row in regional:
        regional_by_key[(row["fold_id"],row["rule_id"])].append(row)
    historical=_metrics_by_key(_read_csv(roots["historical_evaluation_root"]/"holdout_rule_metrics.csv"))
    metrics_2025=_metrics_by_key(_read_csv(roots["temporal_2025_root"]/"rule_metrics_2025.csv"))
    metrics_2026=_metrics_by_key(_read_csv(roots["temporal_2026_root"]/"rule_metrics_2026.csv"))

    classification=[]; spatial_evidence=[]; temporal_evidence=[]; insufficient=[]
    region_names=sorted(set(config["folds"].values()))
    coverage_a=manifests["2025"].get("coverage",{}).get("label","FULL_YEAR_2025")
    coverage_b=manifests["2026"]["coverage"]["label"]
    temporal_state,temporal_reason=temporal_axis_decision(coverage_a,coverage_b,False)
    for fold_id,rid in sorted(selected):
        ar=audit.get((fold_id,rid))
        if ar is None: raise SpatialTemporalError(f"Selected rule missing from selection audit: {fold_id}/{rid}")
        ant=json.loads(ar["antecedent"]); con=json.loads(ar["consequent"])
        if canonical_rule_id(ant,con)!=rid or len(con)!=1:
            raise SpatialTemporalError(f"Selection audit rule ID is invalid: {fold_id}/{rid}")
        key=(fold_id,rid)
        history=historical.get(key); a25=metrics_2025.get(key); b26=metrics_2026.get(key)
        if not history or not a25 or not b26:
            raise SpatialTemporalError(f"One or more period metric rows are missing for {fold_id}/{rid}")
        erows=sorted(regional_by_key.get((fold_id,rid),[]),key=lambda row:row["region"])
        combined=assemble_spatial_rows(erows,history,config["folds"][fold_id])
        spatial=classify_spatial(combined,config["spatial_policy"])
        combined_by_region={row["region"]:row for row in combined}
        for region in region_names:
            row=combined_by_region.get(region)
            spatial_evidence.append({"fold_id":fold_id,"rule_id":rid,"severity":ar["severity_label"],
                                     "region":region,"n":int(row["n_region"]) if row else None,
                                     "antecedent_count":int(row["antecedent_count"]) if row else None,
                                     "consequent_count":int(row["consequent_count"]) if row else None,
                                     "joint_count":int(row["joint_count"]) if row else None,
                                     "support":float(row["support"]) if row else None,
                                     "confidence":float(row["confidence"]) if row and row["confidence"] not in (None, "", "null") else None,
                                     "lift":float(row["lift"]) if row and row["lift"] not in (None, "", "null") else None,
                                     "evidence_source":("NOT_AVAILABLE" if row is None else
                                         "HISTORICAL_HOLDOUT_EVALUATION" if region==config["folds"][fold_id] else "DISCOVERY_REGIONAL_METRICS"),
                                     "spatial_evidence_state":spatial["state"]})
        for period,row,coverage in (("historical_2019_2024",history,"MULTIYEAR_HISTORICAL_HOLDOUT"),
                                    ("2025",a25,coverage_a),("2026",b26,coverage_b)):
            suffix="2025" if period=="2025" else "2026" if period=="2026" else None
            n=int(row["n_holdout"] if period.startswith("historical") else row[f"n_{suffix}"])
            vals={"antecedent_count":int(row["antecedent_count"]),"consequent_count":int(row["consequent_count"]),"joint_count":int(row["joint_count"])}
            temporal_evidence.append({"fold_id":fold_id,"rule_id":rid,"severity":ar["severity_label"],"period":period,
                                      "coverage":coverage,"n":n,**vals,
                                      "support":float(row["support"]),"confidence":float(row["confidence"]) if row["confidence"] not in ("","null") else None,
                                      "lift":float(row["lift"]) if row["lift"] not in ("","null") else None,
                                      "axis_state":temporal_state,"axis_reason":temporal_reason})
        quadrant=None
        if spatial["state"] in ("STABLE","UNSTABLE") and temporal_state in ("STABLE","UNSTABLE"):
            quadrant=f"REGIONALLY_{spatial['state']}_TEMPORALLY_{temporal_state}"
        reason="" if quadrant else (spatial["reason"]+";" if spatial["state"]=="INSUFFICIENT_EVIDENCE" else "")+temporal_reason
        output={"fold_id":fold_id,"holdout_region":config["folds"][fold_id],"rule_id":rid,"severity":ar["severity_label"],
                "antecedent":json.dumps(ant,ensure_ascii=False,separators=(",",":")),"consequent":json.dumps(con,ensure_ascii=False,separators=(",",":")),
                "primary_methods":";".join(sorted(methods_by_rule[(fold_id,rid)])),"method_membership_count":len(methods_by_rule[(fold_id,rid)]),
                "spatial_state":spatial["state"],"spatial_reason":spatial["reason"],
                "regional_confidence_range":spatial["confidence_range"],"minimum_regional_lift":spatial["min_lift"],
                "temporal_state":temporal_state,"temporal_reason":temporal_reason,"quadrant":quadrant,
                "classification_status":"CLASSIFIED" if quadrant else "INSUFFICIENT_EVIDENCE","insufficient_reason":reason}
        classification.append(output)
        if quadrant is None: insufficient.append(output.copy())

    quadrant_counts=[]; membership_counts=[]
    for fold_id in config["folds"]:
        for severity_name in SEVERITIES:
            rows=[r for r in classification if r["fold_id"]==fold_id and r["severity"]==severity_name]
            for bucket in CLASS_BUCKETS:
                quadrant_counts.append({"fold_id":fold_id,"severity":severity_name,"classification":bucket,
                                        "unique_rule_count":sum(r["quadrant"]==bucket for r in rows) if bucket in QUADRANTS else sum(r["classification_status"]=="INSUFFICIENT_EVIDENCE" for r in rows)})
        for method in sorted({m for (f,_),members in methods_by_rule.items() if f==fold_id for m in members}):
            for severity_name in SEVERITIES:
                rows=[r for r in classification if r["fold_id"]==fold_id and r["severity"]==severity_name and method in r["primary_methods"].split(";")]
                for bucket in CLASS_BUCKETS:
                    membership_counts.append({"fold_id":fold_id,"method":method,"severity":severity_name,"classification":bucket,
                                              "rule_membership_count":sum(r["quadrant"]==bucket for r in rows) if bucket in QUADRANTS else sum(r["classification_status"]=="INSUFFICIENT_EVIDENCE" for r in rows)})

    mem_kib=next((int(line.split()[1]) for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines() if line.startswith("MemAvailable:")),0)
    available=mem_kib/(1024*1024); free=shutil.disk_usage(ROOT).free/(1024**3)
    if available<float(config["resource_gates"]["min_available_memory_gib"]) or free<float(config["resource_gates"]["min_free_disk_gib"]):
        raise SpatialTemporalError(f"Resource gate failed: available_memory_gib={available:.3f}, free_disk_gib={free:.3f}")
    config_sha=sha256_file(config_path); code_sha=sha256_file(Path(__file__))
    inputs_digest=hashlib.sha256("".join(sorted(config["inputs"][k] for k in config["inputs"] if k.endswith("_manifest_sha256"))).encode()).hexdigest()
    run_id=f"spatial-temporal-v1-{config['source_id'][:12]}-inputs-{inputs_digest[:10]}-cfg-{config_sha[:10]}-code-{code_sha[:10]}"
    out=ROOT/config["output_root"]/run_id
    if out.exists(): raise SpatialTemporalError(f"Refusing to overwrite existing run: {out}")
    out.mkdir(parents=True)
    try:
        _write_csv(out/"rule_classifications.csv",classification)
        _write_csv(out/"spatial_region_evidence.csv",spatial_evidence)
        _write_csv(out/"temporal_period_evidence.csv",temporal_evidence)
        _write_csv(out/"insufficient_evidence.csv",insufficient)
        _write_csv(out/"quadrant_counts_by_fold_severity.csv",quadrant_counts)
        _write_csv(out/"quadrant_membership_counts_by_fold_method_severity.csv",membership_counts)
        figures=_make_figures(out,classification,config["spatial_policy"])
        files=sorted(path for path in out.iterdir() if path.is_file())
        output_entries=[{"path":p.name,"size_bytes":p.stat().st_size,"sha256":sha256_file(p)} for p in files]
        run_manifest={"status":"PASS","step_id":"BDA-EXT-TEMP-STEP-04","experiment":"C_SPATIAL_TEMPORAL_STABILITY",
                      "run_id":run_id,"config_sha256":config_sha,"code_sha256":code_sha,"source_id":config["source_id"],
                      "step11_artifact_id":config["step11_artifact_id"],"input_run_ids":{key:value for key,value in config["inputs"].items() if key.endswith("_run_id")},
                      "input_manifest_sha256s":{key:value for key,value in config["inputs"].items() if key.endswith("_manifest_sha256")},
                      "primary_methods_group":config["primary_methods_group"],"selected_fold_rule_count":len(classification),
                      "spatial_policy":config["spatial_policy"],"temporal_policy":config["temporal_policy"],
                      "coverage":{"2025":coverage_a,"2026":coverage_b,"matched_window_status":"NOT_AVAILABLE; A/B scoring not rerun"},
                      "classification_counts":{bucket:sum(row["quadrant"]==bucket for row in classification) if bucket in QUADRANTS else len(insufficient) for bucket in CLASS_BUCKETS},
                      "validation":{"all_input_manifests_and_outputs":"PASS","four_method_lock_membership":"PASS","three_region_metric_join":"PASS","contingency_metric_recalculation":"PASS","temporal_matched_window":"INSUFFICIENT_EVIDENCE","quadrant_assignment":"PASS_WITH_TEMPORAL_AXIS_BLOCKED"},
                      "resources":{"available_memory_gib_before_run":round(available,3),"free_disk_gib_before_run":round(free,3),"engine":"Python; no Spark"},"outputs":output_entries}
        _write_json(out/"run_manifest.json",run_manifest)
        for entry in output_entries:
            path=out/entry["path"]
            if path.stat().st_size!=entry["size_bytes"] or sha256_file(path)!=entry["sha256"]:
                raise SpatialTemporalError(f"Generated output fingerprint verification failed: {entry['path']}")
        return {"run_id":run_id,"output_dir":out,"manifest":run_manifest,"figures":len(figures),"selected_rule_count":len(classification),"insufficient_count":len(insufficient)}
    except Exception:
        shutil.rmtree(out,ignore_errors=True)
        raise


def _make_figures(out: Path, rows: list[dict[str, Any]], policy: dict[str, Any]) -> list[Path]:
    cache=Path(tempfile.gettempdir())/"bda-matplotlib-cache"; cache.mkdir(parents=True,exist_ok=True); os.environ.setdefault("MPLCONFIGDIR",str(cache))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.dpi":150,"font.size":9,"axes.spines.top":False,"axes.spines.right":False})
    paths=[]
    colors={"STABLE":"#2e8b57","UNSTABLE":"#c15b50","INSUFFICIENT_EVIDENCE":"#888888"}
    fig,ax=plt.subplots(figsize=(8.5,5.2))
    for state,color in colors.items():
        subset=[r for r in rows if r["spatial_state"]==state and r["regional_confidence_range"] is not None and r["minimum_regional_lift"] is not None]
        if subset: ax.scatter([r["regional_confidence_range"] for r in subset],[r["minimum_regional_lift"] for r in subset],s=24,alpha=.72,label=f"Spatial {state.lower()}",color=color)
    ax.axvline(float(policy["confidence_range_max_inclusive"]),color="#333333",linestyle="--",linewidth=1,label="Confidence-range tolerance = 0.10")
    ax.axhline(1.0,color="#777777",linestyle=":",linewidth=1,label="Lift = 1")
    ax.set(xlabel="Confidence range across three regions",ylabel="Minimum regional lift",title="Historical spatial evidence for frozen primary rules")
    ax.grid(alpha=.2); ax.legend(frameon=False,fontsize=8); fig.tight_layout(); p=out/"spatial_confidence_range_vs_min_lift.png"; fig.savefig(p,bbox_inches="tight"); plt.close(fig); paths.append(p)
    fig,ax=plt.subplots(figsize=(7.5,5.5))
    cells=[[0,0],[0,0]]
    ax.imshow(cells,cmap="Blues",vmin=0,vmax=1,aspect="auto")
    ax.set_xticks([0,1],labels=["Temporal stable","Temporal unstable"])
    ax.set_yticks([0,1],labels=["Regional unstable","Regional stable"])
    for y in range(2):
        for x in range(2): ax.text(x,y,"0",ha="center",va="center",fontsize=18,color="#333333")
    ax.set_title("Spatial × temporal stability quadrants")
    ax.text(.5,-.22,f"No rule assigned: temporal matched-window evidence unavailable. {len(rows)} rules retained in the insufficient-evidence register.",transform=ax.transAxes,ha="center",va="top",wrap=True,fontsize=9)
    fig.tight_layout(); p=out/"spatial_temporal_quadrants.png"; fig.savefig(p,bbox_inches="tight"); plt.close(fig); paths.append(p)
    return paths


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__); parser.add_argument("--config",type=Path,default=None); args=parser.parse_args()
    try:
        result=run(args.config); print("STATUS=PASS"); print(f"RUN_ID={result['run_id']}"); print(f"OUTPUT_DIR={result['output_dir']}")
        print(f"LOCKED_PRIMARY_RULES={result['selected_rule_count']}"); print(f"INSUFFICIENT_TEMPORAL_EVIDENCE={result['insufficient_count']}")
        print(f"FIGURES={result['figures']}"); print("TEMPORAL_QUADRANTS=NOT_ASSIGNED_MATCHED_WINDOW_UNAVAILABLE")
        return 0
    except Exception as exc:
        print("STATUS=FAIL"); print(f"ERROR={type(exc).__name__}: {exc}"); return 1


if __name__=="__main__":
    raise SystemExit(main())
