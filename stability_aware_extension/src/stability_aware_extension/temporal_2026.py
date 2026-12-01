"""Owner-executed partial-year 2026 prospective temporal validation.

Uses the frozen 2019-2024 K=25 selection and historical evaluation, plus the
verified 2025 temporal run as a comparison only. This module does not retune,
mine candidates, infer event IDs, or claim the 2026 file is truly prospective.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import shutil
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "src"))

from bda_arm.shared.preprocessing import classify_severity, map_raw_category, parse_time_bin  # noqa: E402
from stability_aware_extension.spark_mining import sha256_file  # noqa: E402
from stability_aware_extension.temporal_2025 import (  # noqa: E402
    FOLD_HOLDOUT, PROVINCES, TemporalValidationError, _json, _load_frozen_inputs,
    _load_methods, _score,
)


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows({key: "" if value is None else value for key, value in row.items()} for row in rows)


def parse_date_2026(value: str | None) -> tuple[str | None, str]:
    """Strictly parse the observed 2026 D/M/YYYY date representation."""
    if not value:
        return None, "missing"
    if not re.fullmatch(r"\d{1,2}/\d{1,2}/2026", value):
        return None, "unsupported_or_wrong_year"
    try:
        return datetime.strptime(value, "%d/%m/%Y").date().isoformat(), "valid"
    except ValueError:
        return None, "invalid_date"


def source_row_id(source_sha256: str, ordinal: int) -> str:
    return hashlib.sha256(f"{source_sha256}\0{2026}\0{ordinal}".encode("ascii")).hexdigest()


def build_transaction(row: dict[str, str], ordinal: int, config: dict[str, Any], mapping: dict[str, Any]) -> dict[str, Any]:
    schema = config["source_schema"]
    region = config["province_aliases"].get(row.get(schema["province_column"], ""))
    if region not in PROVINCES:
        return {"eligible": False, "reason": "outside_three_provinces", "province": region}
    occurrence_date, date_status = parse_date_2026(row.get(schema["date_column"]))
    time_token, time_status, _ = parse_time_bin(row.get(schema["time_column"]))
    severity, severity_status, mixed_fatal, mixed_injury = classify_severity(
        row.get(schema["fatality_column"]), row.get(schema["serious_injury_column"]), row.get(schema["minor_injury_column"])
    )
    raw_fields = {
        "road": row.get(schema["road_column"]), "vehicle": row.get(schema["vehicle_column"]),
        "location": row.get(schema["location_column"]), "collision": row.get(schema["collision_column"]),
        "cause": row.get(schema["cause_column"]), "weather": row.get(schema["weather_column"]),
    }
    factors = mapping.get("factors", {})
    categories: dict[str, str | None] = {"time": time_token, "month": str(int(occurrence_date[5:7])) if occurrence_date else None}
    for name, raw_value in raw_fields.items():
        categories[name] = map_raw_category(name, raw_value, factors.get(name, {}).get("values", {}))
    reasons = []
    if severity is None:
        reasons.append("unclassified_severity")
    if date_status != "valid":
        reasons.append("invalid_occurrence_date")
    if time_status not in ("valid", "missing"):
        reasons.append("invalid_occurrence_time")
    if categories["road"] is None:
        reasons.append("missing_required_road")
    if categories["vehicle"] is None:
        reasons.append("missing_required_vehicle")
    if reasons:
        return {"eligible": False, "reason": ";".join(reasons), "province": region,
                "date_status": date_status, "time_status": time_status, "severity_status": severity_status}
    return {
        "eligible": True, "source_year": 2026, "source_file": "accident2026.csv",
        "source_record_number": ordinal, "source_row_id": source_row_id(config["expected_source_sha256"], ordinal),
        "source_event_id": None, "event_identity_status": "UNAVAILABLE_NO_ACC_CODE", "province": region,
        "source_id": config["historical_source_id"],
        "evaluation_fold_id": next(fold_id for fold_id, holdout in FOLD_HOLDOUT.items() if holdout == region),
        "occurrence_date": occurrence_date, "severity": severity,
        "items": sorted({token for token in categories.values() if token} | {f"SEVERITY_{severity}"}),
        "missing_factors": sorted(name for name, token in categories.items() if token is None),
        "date_status": date_status, "time_status": time_status,
        "mixed_fatal_outcomes": mixed_fatal, "mixed_injury_outcomes": mixed_injury,
    }


def _verify_2025_manifest(config: dict[str, Any]) -> tuple[Path, dict[str, Any]]:
    root = ROOT / config["temporal_2025_output_root"]
    manifest_path = root / "run_manifest.json"
    manifest = _json(manifest_path)
    if manifest.get("status") != "PASS" or manifest.get("run_id") != config["temporal_2025_run_id"]:
        raise TemporalValidationError("2025 comparison run is not the pinned PASS run")
    if sha256_file(manifest_path) != config["temporal_2025_manifest_sha256"]:
        raise TemporalValidationError("2025 final manifest hash differs from the 2026 configuration pin")
    for entry in manifest.get("outputs", []):
        path = root / entry["path"]
        if not path.is_file() or path.stat().st_size != entry["size_bytes"] or sha256_file(path) != entry["sha256"]:
            raise TemporalValidationError(f"2025 output fingerprint mismatch: {entry['path']}")
    if len(manifest.get("outputs", [])) != 10:
        raise TemporalValidationError("2025 manifest does not contain its ten final output records")
    return root, manifest


def _verify_source(config: dict[str, Any]) -> tuple[Path, dict[str, Any], str]:
    intake_path = ROOT / config["source_intake_manifest"]
    intake = _json(intake_path)
    historical_path = ROOT / config["historical_raw_manifest"]
    if sha256_file(historical_path) != config["historical_manifest_sha256"]:
        raise TemporalValidationError("Frozen historical source manifest changed")
    if intake.get("historical_source_id") != config["historical_source_id"] or intake.get("frozen_historical_manifest_sha256") != config["historical_manifest_sha256"]:
        raise TemporalValidationError("Temporal intake is not linked to the frozen historical sources")
    source_entry = next((item for item in intake.get("sources", []) if item.get("year_label") == 2026), None)
    if not source_entry or source_entry.get("filename") != config["source_filename"] or source_entry.get("sha256") != config["expected_source_sha256"] or source_entry.get("size_bytes") != config["expected_size_bytes"]:
        raise TemporalValidationError("2026 intake record differs from the pinned filename, size, or hash")
    source_path = ROOT / source_entry["repository_path"]
    if not source_path.is_file() or source_path.stat().st_size != config["expected_size_bytes"] or sha256_file(source_path) != config["expected_source_sha256"]:
        raise TemporalValidationError("2026 raw source fingerprint mismatch")
    return source_path, intake, sha256_file(intake_path)


def _profile_and_materialize(source_path: Path, config: dict[str, Any], mapping: dict[str, Any], vocabulary: set[str]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    schema = config["source_schema"]
    transactions: list[dict[str, Any]] = []
    rows = 0
    raw_by_region: Counter[str] = Counter()
    eligible_by_region: Counter[str] = Counter()
    severity_by_region: Counter[tuple[str, str]] = Counter()
    excluded: Counter[str] = Counter()
    excluded_rows = 0
    date_statuses: Counter[str] = Counter()
    time_statuses: Counter[str] = Counter()
    months: Counter[tuple[str, int]] = Counter()
    dates_by_region: dict[str, list[str]] = {region: [] for region in PROVINCES}
    oov: Counter[str] = Counter()
    with source_path.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        headers = reader.fieldnames or []
        expected_headers = schema["expected_headers"]
        if headers != expected_headers or len(headers) != schema["expected_header_count"] or len(set(headers)) != len(headers):
            raise TemporalValidationError("2026 header names/order differ from the pinned source-verified schema")
        for ordinal, row in enumerate(reader, start=1):
            rows += 1
            if len(row) != len(headers) or None in row:
                raise TemporalValidationError(f"Malformed CSV record width at logical record {ordinal}")
            year_value = row.get(schema["year_column"], "")
            if year_value not in ("2026", "2569", "2,026"):
                raise TemporalValidationError(f"Unexpected source year at record {ordinal}: {year_value!r}")
            region = config["province_aliases"].get(row.get(schema["province_column"], ""))
            built = build_transaction(row, ordinal, config, mapping)
            if region in PROVINCES:
                raw_by_region[region] += 1
                date_statuses[built.get("date_status", "not_evaluated")] += 1
                time_statuses[built.get("time_status", "not_evaluated")] += 1
                if built.get("occurrence_date"):
                    dates_by_region[region].append(built["occurrence_date"])
                    months[(region, int(built["occurrence_date"][5:7]))] += 1
            if not built["eligible"]:
                excluded_rows += 1
                excluded.update((built.get("reason") or "unknown").split(";"))
                continue
            eligible_by_region[region] += 1
            severity_by_region[(region, built["severity"])] += 1
            for token in built["items"]:
                if not token.startswith("SEVERITY_") and token not in vocabulary:
                    oov[token] += 1
            transactions.append(built)
    expected = config["expected_pre_scoring_counts"]
    observed_by_region = {province: eligible_by_region[province] for province in PROVINCES}
    observed_raw = {province: raw_by_region[province] for province in PROVINCES}
    observed_severity = {province: {severity: severity_by_region[(province, severity)] for severity in ("FATAL", "MAJOR", "MINOR")} for province in PROVINCES}
    if rows != expected["raw_rows"] or len(transactions) != expected["eligible_total"] or observed_by_region != expected["eligible_by_region"]:
        raise TemporalValidationError(f"Pinned 2026 population mismatch: rows={rows}, eligible={observed_by_region}")
    if rows != len(transactions) + excluded_rows:
        raise TemporalValidationError("Parsed source rows do not equal eligible plus excluded rows")
    if observed_raw != expected["raw_target_rows_by_region"] or observed_severity != expected["severity_by_region"]:
        raise TemporalValidationError("2026 raw target-region or severity counts differ from source-verified preflight")
    if dict(excluded).get("missing_required_vehicle", 0) != expected["excluded_reason_counts"]["missing_required_vehicle"]:
        raise TemporalValidationError("Expected missing-required-vehicle exclusion count changed")
    observed_months = sorted({month for _, month in months})
    if observed_months != config["coverage"]["expected_months"]:
        raise TemporalValidationError(f"Observed 2026 month coverage changed: {observed_months}")
    all_dates = [value for values in dates_by_region.values() for value in values]
    coverage = config["coverage"]
    if min(all_dates) != coverage["minimum_date"] or max(all_dates) != coverage["maximum_date"]:
        raise TemporalValidationError("Observed 2026 occurrence-date range differs from the pinned partial-year coverage")
    audit = {
        "status": "PASS", "source_file": config["source_filename"], "source_sha256": config["expected_source_sha256"],
        "rows": rows, "columns": headers, "column_count": len(headers), "encoding": "UTF-8 with BOM handling",
        "coverage_label": coverage["label"], "occurrence_date_min": min(all_dates), "occurrence_date_max": max(all_dates),
        "observed_months": observed_months, "acquisition_date": coverage["acquisition_date"], "source_cutoff_date": coverage["source_cutoff_date"],
        "prospective_status": coverage["prospective_status"], "raw_target_rows_by_region": observed_raw,
        "eligible_rows": len(transactions), "eligible_by_region": observed_by_region, "severity_by_region": observed_severity,
        "excluded_rows": excluded_rows,
        "excluded_reason_counts": dict(sorted(excluded.items())), "parsed_rows_accounted_for": rows,
        "event_identity": config["event_identity"], "historical_event_overlap": "NOT_TESTABLE_NO_SOURCE_EVENT_ID",
        "date_status_counts": dict(date_statuses), "time_status_counts": dict(time_statuses),
        "monthly_eligible_records": [{"province": province, "month": month, "rows": sum(1 for tx in transactions if tx["province"] == province and int(tx["occurrence_date"][5:7]) == month)} for province in PROVINCES for month in observed_months],
        "out_of_historical_vocabulary_tokens": dict(sorted(oov.items())),
        "mapping_notes": {
            "location": "2026 primary location column adapted to the shared location factor; secondary location field retained in schema audit but not concatenated.",
            "collision": "2026 collision column name differs from historical spelling; mapped to the existing collision factor without relabeling source values.",
            "event_id": "ACC_CODE is absent; source-row hash is provenance only, not an event identity substitute."
        }
    }
    return transactions, audit


def _rename_2026(detail: list[dict[str, Any]], summaries: list[dict[str, Any]], severity: list[dict[str, Any]], comparisons: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], ...]:
    detail_out=[]
    for row in detail:
        detail_out.append({(key.replace("2025", "2026") if "2025" in key else key): value for key, value in row.items()})
    summary_out=[]
    for row in summaries:
        summary_out.append({key.replace("2025", "2026"): value for key, value in row.items()})
    severity_out=[]
    for row in severity:
        severity_out.append({key.replace("2025", "2026"): value for key, value in row.items()})
    comparisons_out=[]
    for row in comparisons:
        renamed={key.replace("2025", "2026"): value for key, value in row.items()}
        renamed["temporal_2026_retained"] = renamed.pop("temporal_2026_retained")
        comparisons_out.append(renamed)
    return detail_out, summary_out, severity_out, comparisons_out


def _cross_temporal(root_2025: Path, comparisons_2026: list[dict[str, Any]]) -> list[dict[str, Any]]:
    path=root_2025/"historical_vs_2025.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        rows=list(csv.DictReader(stream))
    index={(row["fold_id"],row["method"],row["rule_id"]):row for row in rows}
    result=[]
    for current in comparisons_2026:
        key=(current["fold_id"],current["method"],current["rule_id"])
        old=index.get(key)
        if old is None:
            raise TemporalValidationError(f"2025 same-method rule comparison missing for {key}")
        item=dict(current)
        item.update({"temporal_2025_retained":old["temporal_2025_retained"],
                     "support_2025":old["support_2025"],"confidence_2025":old["confidence_2025"],"lift_2025":old["lift_2025"]})
        # The owner explicitly required no repeat 2025 scoring. Full-year 2025
        # metrics and Jan-Oct 2026 metrics therefore remain side-by-side only.
        item["comparison_window_status"] = "NOT_COMPARABLE_2025_FULL_YEAR_VS_2026_JAN_OCT"
        item["retention_2026_minus_2025"] = None
        for metric in ("support","confidence","lift"):
            item[f"{metric}_delta_2026_minus_2025"] = None
        result.append(item)
    if len(result) != len(rows):
        raise TemporalValidationError("2025 and 2026 method/rule comparison row counts differ")
    return result


def _figures(out: Path, audit: dict[str, Any], summaries: list[dict[str, Any]]) -> list[Path]:
    cache=Path(tempfile.gettempdir())/"bda-matplotlib-cache"; cache.mkdir(exist_ok=True)
    os.environ.setdefault("MPLCONFIGDIR",str(cache))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.dpi":150,"font.size":9,"axes.spines.top":False,"axes.spines.right":False})
    files=[]
    fig,ax=plt.subplots(figsize=(9,4))
    monthly=audit["monthly_eligible_records"]
    for province in PROVINCES:
        d={r["month"]:r["rows"] for r in monthly if r["province"]==province}
        ax.plot(range(1,11),[d.get(m,0) for m in range(1,11)],marker="o",label=province.replace("_"," "))
    ax.set(xticks=range(1,11),xlabel="Occurrence month (2026)",ylabel="Eligible source records",title="Monthly eligible records by province (partial-year 2026)")
    ax.grid(alpha=.2); ax.legend(frameon=False); fig.tight_layout(); p=out/"monthly_eligible_records_2026.png"; fig.savefig(p,bbox_inches="tight"); plt.close(fig); files.append(p)
    rows=[r for r in summaries if r["method"].startswith("four_method:")]
    methods=sorted({r["method"] for r in rows})
    fig,axes=plt.subplots(1,3,figsize=(13,4.1),sharey=True)
    for ax,province in zip(axes,PROVINCES,strict=True):
        chosen=[r for r in rows if r["holdout_region"]==province]
        labels=[m.split(":",1)[1].replace("_","\n") for m in methods]
        historical=[float(next(r for r in chosen if r["method"]==m)["historical_retention_fraction"]) for m in methods]
        current=[float(next(r for r in chosen if r["method"]==m)["retention_fraction"]) for m in methods]
        x=list(range(len(methods))); w=.36
        ax.bar([i-w/2 for i in x],historical,w,label="Historical all-year reference (unmatched)",color="#527da8")
        ax.bar([i+w/2 for i in x],current,w,label="2026 partial-year",color="#d18b32")
        ax.set(xticks=x,xticklabels=labels,title=province.replace("_"," "),ylim=(0,1)); ax.grid(axis="y",alpha=.2)
    axes[0].set_ylabel("Retained / frozen K_eff"); axes[-1].legend(frameon=False,fontsize=8); fig.suptitle("Frozen K=25 retention: historical vs partial-year 2026")
    fig.tight_layout(); p=out/"historical_vs_2026_retention.png"; fig.savefig(p,bbox_inches="tight"); plt.close(fig); files.append(p)
    fig,ax=plt.subplots(figsize=(9,4.3))
    labels=[p.replace("_"," ") for p in PROVINCES]; sev_names=("FATAL","MAJOR","MINOR")
    x=list(range(len(PROVINCES))); width=.24
    colors=("#a23b3b","#d08b32","#527da8")
    for idx,severity_name in enumerate(sev_names):
        values=[audit["severity_by_region"][province][severity_name] for province in PROVINCES]
        ax.bar([pos+(idx-1)*width for pos in x],values,width,label=severity_name,color=colors[idx])
    ax.set(xticks=x,xticklabels=labels,ylabel="Eligible source records",title="2026 partial-year eligible records by event-level severity"); ax.grid(axis="y",alpha=.2); ax.legend(frameon=False)
    fig.tight_layout(); p=out/"severity_population_2026.png"; fig.savefig(p,bbox_inches="tight"); plt.close(fig); files.append(p)
    return files


def run(config_path: Path | str | None = None) -> dict[str, Any]:
    config_path=Path(config_path or ROOT/"stability_aware_extension/configs/temporal_2026_v1.json")
    config=_json(config_path)
    # Reuse the 2025 loader solely to validate common historical, STEP-11, selection-lock and evaluation inputs.
    base_config=_json(ROOT/config["temporal_2025_config"])
    frozen=_load_frozen_inputs(base_config)
    _,lock,mapping,historical,audit_index,vocabulary,historical_summaries,historical_severity=frozen
    selection_root=ROOT/config["selection_root"]
    selection_lock_path=selection_root/"selection_lock.json"
    if sha256_file(selection_lock_path)!=config["selection_lock_sha256"]:
        raise TemporalValidationError("Frozen main selection lock hash differs from the 2026 pin")
    source_path,intake,intake_sha=_verify_source(config)
    y25_root,y25_manifest=_verify_2025_manifest(config)
    resources={"available_memory_gib":round(next(float(line.split()[1])/1024/1024 for line in Path("/proc/meminfo").read_text().splitlines() if line.startswith("MemAvailable:")),3),
               "free_disk_gib":round(shutil.disk_usage(ROOT).free/1024**3,3)}
    if resources["available_memory_gib"]<config["execution"]["min_available_memory_gib"] or resources["free_disk_gib"]<config["execution"]["min_free_disk_gib"]:
        raise TemporalValidationError(f"Resource safety gate failed: {resources}")
    transactions,profile=_profile_and_materialize(source_path,config,mapping,vocabulary)
    methods,candidates=_load_methods(lock,audit_index)
    detail,summaries,severity,comparisons=_score(transactions,methods,candidates,historical,historical_summaries,historical_severity,config["metrics"])
    detail,summaries,severity,comparisons=_rename_2026(detail,summaries,severity,comparisons)
    cross=_cross_temporal(y25_root,comparisons)
    config_sha=sha256_file(config_path)
    code_digest=hashlib.sha256()
    for code_path in (Path(__file__), Path(__file__).with_name("temporal_2025.py"),
                      ROOT/"src/bda_arm/shared/preprocessing.py", ROOT/"stability_aware_extension/src/stability_aware_extension/spark_mining.py"):
        code_digest.update(code_path.relative_to(ROOT).as_posix().encode("utf-8")+b"\0")
        code_digest.update(code_path.read_bytes())
    code_hash=code_digest.hexdigest()
    run_id=f"temporal-2026-v1-{config['expected_source_sha256'][:12]}-cfg-{config_sha[:10]}-code-{code_hash[:10]}"
    out=ROOT/config["output_root"]/run_id
    if out.exists():
        raise TemporalValidationError(f"Refusing to overwrite existing run: {out}")
    out.mkdir(parents=True)
    try:
        for tx in transactions:
            tx["items_json"]=json.dumps(tx.pop("items"),ensure_ascii=False,separators=(",",":"))
            tx["missing_factors_json"]=json.dumps(tx.pop("missing_factors"),ensure_ascii=False,separators=(",",":"))
        _write_csv(out/"transactions_2026_eligible.csv",transactions)
        _write_json(out/"schema_coverage_audit.json",profile)
        _write_csv(out/"rule_metrics_2026.csv",detail)
        _write_csv(out/"method_summary_2026.csv",summaries)
        _write_csv(out/"severity_summary_2026.csv",severity)
        _write_csv(out/"historical_vs_2026.csv",comparisons)
        _write_csv(out/"cross_temporal_2025_2026.csv",cross)
        figures=_figures(out,profile,summaries)
        files=sorted(path for path in out.iterdir() if path.is_file())
        outputs=[{"path":p.name,"size_bytes":p.stat().st_size,"sha256":sha256_file(p)} for p in files]
        manifest={"status":"PASS","step_id":"BDA-EXT-TEMP-STEP-03","experiment":"B_2026_PARTIAL_YEAR_PROSPECTIVE_TEMPORAL_VALIDATION",
                  "run_id":run_id,"config_sha256":config_sha,"code_sha256":code_hash,"source_id":config["historical_source_id"],
                  "source_sha256":config["expected_source_sha256"],"source_size_bytes":config["expected_size_bytes"],
                  "source_intake_manifest_sha256":intake_sha,"coverage":config["coverage"],"event_identity":config["event_identity"],
                  "category_mapping_sha256":sha256_file(ROOT/config["category_mapping"]),
                  "temporal_2025_config_sha256":sha256_file(ROOT/config["temporal_2025_config"]),
                  "step11_artifact_id":config["step11_artifact_id"],"selection_run_id":config["selection_run_id"],
                  "selection_lock_sha256":config["selection_lock_sha256"],"historical_evaluation_run_id":config["historical_evaluation_run_id"],
                  "historical_evaluation_manifest_sha256":sha256_file(ROOT/config["historical_evaluation_root"]/"run_manifest.json"),
                  "temporal_2025_run_id":config["temporal_2025_run_id"],"temporal_2025_manifest_sha256":sha256_file(y25_root/"run_manifest.json"),
                  "population":{"rows":len(transactions),"by_region":profile["eligible_by_region"],"severity_by_region":profile["severity_by_region"],"unresampled":True},
                  "prospective_claim":"NOT_VERIFIED_ACQUISITION_AND_CUTOFF_UNKNOWN","validation":{"source":"PASS","schema":"PASS","date_coverage":"PASS","frozen_lock":"PASS","2025_manifest_outputs":"PASS","row_accounting":"PASS","event_overlap":"NOT_TESTABLE_NO_ACC_CODE","scoring":"PASS","cross_temporal_join":"PASS"},
                  "resources":resources,"outputs":outputs}
        _write_json(out/"run_manifest.json",manifest)
        # Re-open and verify every generated output fingerprint before reporting PASS.
        for item in manifest["outputs"]:
            path=out/item["path"]
            if path.stat().st_size!=item["size_bytes"] or sha256_file(path)!=item["sha256"]:
                raise TemporalValidationError(f"Output hash verification failed: {item['path']}")
        return {"run_id":run_id,"output_dir":out,"manifest":manifest,"figure_count":len(figures),"rule_count":len(detail),"method_rows":len(summaries)}
    except Exception:
        shutil.rmtree(out,ignore_errors=True)
        raise


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,default=None)
    args=parser.parse_args()
    try:
        result=run(args.config)
        print("STATUS=PASS")
        print(f"RUN_ID={result['run_id']}")
        print(f"OUTPUT_DIR={result['output_dir']}")
        print(f"ELIGIBLE_ROWS={result['manifest']['population']['rows']}")
        print(f"COVERAGE={result['manifest']['coverage']['label']}")
        print(f"EVENT_OVERLAP={result['manifest']['validation']['event_overlap']}")
        print(f"RULE_ROWS={result['rule_count']} METHOD_ROWS={result['method_rows']} FIGURES={result['figure_count']}")
        print("PROSPECTIVE_STATUS=NOT_VERIFIABLE_FROM_FILE_METADATA")
        return 0
    except Exception as exc:
        print("STATUS=FAIL")
        print(f"ERROR={type(exc).__name__}: {exc}")
        return 1


if __name__=="__main__":
    raise SystemExit(main())
