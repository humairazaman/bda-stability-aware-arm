"""Matched Jan-Oct 2025/2026 rule validation and spatial-temporal classification.

The owner runs this module manually. It reuses verified A/B transactions, the
frozen four-method K=25 lock, previous spatial classifications, and STEP-11
historical item transactions. It never modifies or overwrites those artifacts.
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
from datetime import date
from pathlib import Path
from typing import Any

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"src"))
from stability_aware_extension.spark_mining import canonical_rule_id, sha256_file  # noqa: E402
from stability_aware_extension.temporal_2025 import TemporalValidationError, _json  # noqa: E402

REGIONS=("BANGKOK","CHONBURI","NAKHON_RATCHASIMA")
SEVERITIES=("FATAL","MAJOR","MINOR")
METHOD_GROUP="four_method_selected_rule_ids"
QUADRANTS=("REGIONALLY_STABLE_TEMPORALLY_STABLE","REGIONALLY_STABLE_TEMPORALLY_UNSTABLE",
           "REGIONALLY_UNSTABLE_TEMPORALLY_STABLE","REGIONALLY_UNSTABLE_TEMPORALLY_UNSTABLE")
CLASS_BUCKETS=QUADRANTS+("INSUFFICIENT_EVIDENCE",)


class MatchedTemporalError(RuntimeError):
    """Raised when pinned inputs, cohort windows, or comparisons are invalid."""


def _read_csv(path:Path)->list[dict[str,str]]:
    try:
        with path.open(encoding="utf-8",newline="") as stream:return list(csv.DictReader(stream))
    except (OSError,UnicodeDecodeError,csv.Error) as exc: raise MatchedTemporalError(f"Cannot read {path}: {exc}") from exc


def _write_csv(path:Path,rows:list[dict[str,Any]])->None:
    fields=list(rows[0]) if rows else []
    with path.open("w",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=fields,extrasaction="ignore");writer.writeheader()
        writer.writerows({key:"" if value is None else value for key,value in row.items()} for row in rows)


def _write_json(path:Path,value:Any)->None:
    path.write_text(json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+"\n",encoding="utf-8")


def in_date_window(value:str, start:str, end:str)->bool:
    try: parsed=date.fromisoformat(value); lo=date.fromisoformat(start); hi=date.fromisoformat(end)
    except ValueError as exc: raise MatchedTemporalError(f"Invalid ISO date in matched cohort: {value!r}") from exc
    return lo<=parsed<=hi


def month_window_match(months_by_period:dict[str,set[int]], expected_months:set[int])->bool:
    return bool(months_by_period) and all(months==expected_months for months in months_by_period.values())


def resource_gate(config:dict[str,Any])->dict[str,float]:
    limits=config["resource_gates"]
    try:
        available_kib=next(int(line.split()[1]) for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines() if line.startswith("MemAvailable:"))
    except (OSError,StopIteration,ValueError) as exc:
        raise MatchedTemporalError(f"Cannot verify available-memory safety gate: {exc}") from exc
    available_gib=available_kib/(1024*1024)
    free_gib=shutil.disk_usage(ROOT).free/(1024**3)
    if available_gib<float(limits["min_available_memory_gib"]):
        raise MatchedTemporalError(f"Memory gate failed: {available_gib:.3f} GiB available")
    if free_gib<float(limits["min_free_disk_gib"]):
        raise MatchedTemporalError(f"Disk gate failed: {free_gib:.3f} GiB free")
    return {"available_memory_gib_before_run":round(available_gib,3),"free_disk_gib_before_run":round(free_gib,3)}


def evidence_metrics(n:int,a:int,y:int,j:int,floor:dict[str,Any])->dict[str,Any]:
    if n<=0 or min(a,y,j)<0 or max(a,y,j)>n or not max(0,a+y-n)<=j<=min(a,y):
        raise MatchedTemporalError("Invalid contingency counts")
    support=j/n; confidence=j/a if a else None; lift=j*n/(a*y) if a and y else None
    support_ok=j*int(floor["min_support_denominator"])>=n*int(floor["min_support_numerator"])
    evidence=(a>=int(floor["min_antecedent_count"]) and j>=int(floor["min_joint_count"]) and support_ok)
    evaluable=confidence is not None and lift is not None
    retained=evidence and evaluable and lift>1.0
    if not evaluable: status="UNDEFINED_METRIC"
    elif not evidence: status="BELOW_EVIDENCE_FLOOR"
    elif lift<=1.0: status="LIFT_NOT_ABOVE_ONE"
    else: status="RETAINED"
    return {"n":n,"antecedent_count":a,"consequent_count":y,"joint_count":j,
            "support":support,"confidence":confidence,"lift":lift,
            "support_floor_qualified":support_ok,"evidence_qualified":evidence,
            "evaluable":evaluable,"retained":retained,"evaluation_status":status}


def classify_temporal(period_metrics:dict[str,dict[str,Any]], confidence_limit:float)->dict[str,Any]:
    required={"historical","2025","2026"}
    if set(period_metrics)!=required:
        return {"state":"INSUFFICIENT_EVIDENCE","reason":"missing_matched_period_metrics","confidence_range":None,"minimum_lift":None}
    if any(not row["evidence_qualified"] or not row["evaluable"] for row in period_metrics.values()):
        reasons=sorted({row["evaluation_status"] for row in period_metrics.values() if not row["evidence_qualified"] or not row["evaluable"]})
        return {"state":"INSUFFICIENT_EVIDENCE","reason":"period_evidence_floor_or_metric_failure:"+";".join(reasons),"confidence_range":None,"minimum_lift":None}
    confidences=[float(row["confidence"]) for row in period_metrics.values()]
    lifts=[float(row["lift"]) for row in period_metrics.values()]
    spread=max(confidences)-min(confidences); min_lift=min(lifts)
    if spread<=float(confidence_limit) and min_lift>1:
        return {"state":"STABLE","reason":"three_matched_periods_within_confidence_tolerance_and_lift_above_one","confidence_range":spread,"minimum_lift":min_lift}
    reasons=[]
    if spread>float(confidence_limit):reasons.append("confidence_range_exceeds_tolerance")
    if min_lift<=1:reasons.append("period_lift_not_above_one")
    return {"state":"UNSTABLE","reason":";".join(reasons),"confidence_range":spread,"minimum_lift":min_lift}


def combine_axes(spatial_state:str,temporal_state:str)->tuple[str|None,str]:
    if spatial_state not in ("STABLE","UNSTABLE") or temporal_state not in ("STABLE","UNSTABLE"):
        return None,"INSUFFICIENT_EVIDENCE"
    return f"REGIONALLY_{spatial_state}_TEMPORALLY_{temporal_state}","CLASSIFIED"


def quadrant_counts(classes:list[dict[str,Any]])->Counter[str]:
    """Count every fold-rule once, assigning blank quadrants to insufficient evidence."""
    return Counter(row.get("quadrant") or "INSUFFICIENT_EVIDENCE" for row in classes)


def validate_locked_fold(fold:dict[str,Any])->dict[str,list[str]]:
    methods=fold.get(METHOD_GROUP)
    if not isinstance(methods,dict) or len(methods)!=4:
        raise MatchedTemporalError("Primary four-method lock group must contain exactly four methods")
    k=int(fold.get("summary",{}).get("k_eff_four_methods",-1))
    if k<=0 or any(len(ids)!=k or len(set(ids))!=len(ids) for ids in methods.values()):
        raise MatchedTemporalError("Frozen K_eff lock size or rule ID uniqueness check failed")
    return methods


def _verify_run(root:Path,run_id:str,manifest_sha:str)->dict[str,Any]:
    path=root/"run_manifest.json"; manifest=_json(path)
    if sha256_file(path)!=manifest_sha or manifest.get("status")!="PASS" or manifest.get("run_id")!=run_id:
        raise MatchedTemporalError(f"Pinned run manifest mismatch: {run_id}")
    for entry in manifest.get("outputs",[]):
        file=root/entry["path"]
        if not file.is_file() or file.stat().st_size!=entry["size_bytes"] or sha256_file(file)!=entry["sha256"]:
            raise MatchedTemporalError(f"Input artifact hash/size mismatch: {run_id}/{entry['path']}")
    if not manifest.get("outputs"):raise MatchedTemporalError(f"No indexed outputs in {run_id}")
    return manifest


def _tokens(value:Any)->list[str]:
    if isinstance(value,list):return [str(x) for x in value]
    if isinstance(value,str):
        result=json.loads(value)
        if isinstance(result,list):return [str(x) for x in result]
    raise MatchedTemporalError("Transaction items must be an array or JSON array")


def _read_temporal_population(path:Path,period:str,config:dict[str,Any])->tuple[list[dict[str,Any]],dict[str,Any]]:
    rows=_read_csv(path); spec=config["periods"][period]
    start=spec.get("start_date",f"{2025 if period=='2025' else 2026}-01-01")
    end=spec.get("end_date",f"{2025 if period=='2025' else 2026}-10-31")
    expected=config["expected_temporal_populations"][period]
    data=[]; ids=set(); region_counts=Counter(); severity_counts=Counter(); month_counts=Counter(); all_dates=[]
    for ordinal,row in enumerate(rows,1):
        province=row.get("province")
        dt=row.get("date") if period=="2025" else row.get("occurrence_date")
        if province not in REGIONS:raise MatchedTemporalError(f"Unexpected region in {period} eligible transaction row {ordinal}")
        if not in_date_window(dt or "",start,end):
            if period=="2025":continue
            raise MatchedTemporalError(f"2026 eligible artifact contains a record outside the pinned Jan-Oct window: {dt}")
        source_id=row.get("source_row_id")
        if not source_id or source_id in ids:raise MatchedTemporalError(f"Missing/duplicate source row identity in {period}: {source_id}")
        ids.add(source_id)
        items=_tokens(row.get("items") if period=="2025" else row.get("items_json"))
        labels=[token for token in items if token.startswith("SEVERITY_")]
        severity=row.get("severity")
        if len(labels)!=1 or labels[0]!=f"SEVERITY_{severity}":
            raise MatchedTemporalError(f"Severity token mismatch in {period} eligible transaction {source_id}")
        month=int(dt[5:7]); region_counts[province]+=1; severity_counts[(province,severity)]+=1; month_counts[(province,month)]+=1; all_dates.append(dt)
        data.append({"source_row_id":source_id,"source_year":2025 if period=="2025" else 2026,
                     "region":province,"severity":severity,"items":items,"date":dt,"month":month})
    observed={region:region_counts[region] for region in REGIONS}
    if len(data)!=int(expected["total"]) or observed!=expected["by_region"]:
        raise MatchedTemporalError(f"{period} matched Jan-Oct cohort drift: {len(data)} rows / {observed}")
    month_set={month for (_,month),count in month_counts.items() if count>0}
    if month_set!=set(spec["months"]):raise MatchedTemporalError(f"{period} matched period month coverage mismatch: {sorted(month_set)}")
    audit={"period":spec["label"],"rows":len(data),"by_region":observed,
           "severity_by_region":{region:{s:severity_counts[(region,s)] for s in SEVERITIES} for region in REGIONS},
           "date_min":min(all_dates),"date_max":max(all_dates),"observed_months":sorted(month_set),
           "monthly_rows":[{"region":region,"month":month,"rows":count} for (region,month),count in sorted(month_counts.items())]}
    return data,audit


def _historical_month_window(config:dict[str,Any],step11:dict[str,Any])->tuple[list[dict[str,Any]],dict[str,Any]]:
    try:
        from pyspark.sql import SparkSession,functions as F
    except ImportError as exc:raise MatchedTemporalError("Existing PySpark installation is required to read frozen STEP-11 items") from exc
    tx_path=ROOT/step11["outputs"]["transactions"]/"items"
    event_dir=Path(tempfile.mkdtemp(prefix="bda-matched-temporal-spark-events-"))
    spark=None
    try:
        spark=(SparkSession.builder.master("local[2]").appName("bda-matched-temporal-window")
               .config("spark.ui.enabled","false").config("spark.driver.memory","2g")
               .config("spark.sql.shuffle.partitions","4").config("spark.eventLog.enabled","false").getOrCreate())
        spark.sparkContext.setLogLevel("ERROR")
        frame=spark.read.parquet(str(tx_path))
        required={"source_id","source_row_id","source_year","region","severity_label","items"}
        if required-set(frame.columns):raise MatchedTemporalError(f"STEP-11 items schema missing columns: {sorted(required-set(frame.columns))}")
        if frame.schema["items"].dataType.simpleString()!="array<string>":raise MatchedTemporalError("STEP-11 item field is not array<string>")
        wrong=frame.where(F.col("source_id")!=F.lit(config["source_id"])).limit(1).count()
        if wrong:raise MatchedTemporalError("STEP-11 item rows carry a different source ID")
        years=config["periods"]["historical"]["years"]
        base=frame.where(F.col("source_year").isin(years)&F.col("region").isin(list(REGIONS)))
        month_tokens=[str(month) for month in config["periods"]["historical"]["months"]]
        all_month_tokens=[str(month) for month in range(1,13)]
        month_array=F.array(*[F.lit(token) for token in month_tokens])
        all_month_array=F.array(*[F.lit(token) for token in all_month_tokens])
        selected=(base.withColumn("_all_months",F.array_intersect(F.col("items"),all_month_array))
                  .withColumn("_matched_months",F.array_intersect(F.col("items"),month_array))
                  .where((F.size(F.col("_all_months"))==1)&(F.size(F.col("_matched_months"))==1)))
        base_count=base.count(); selected_count=selected.count()
        if selected_count>int(config["historical_spark"]["max_driver_rows"]):
            raise MatchedTemporalError(f"Historical matched window exceeds bounded driver limit: {selected_count}")
        transactions=[]; ids=set(); month_counts=Counter(); region_counts=Counter(); severity_counts=Counter(); year_counts=Counter()
        for row in selected.select("source_row_id","source_year","region","severity_label","items","_all_months","_matched_months").toLocalIterator():
            d=row.asDict(recursive=True); rid=d["source_row_id"]
            if not rid or rid in ids:raise MatchedTemporalError(f"Duplicate historical source_row_id: {rid}")
            ids.add(rid); months=d["_matched_months"]
            if len(d["_all_months"])!=1 or len(months)!=1 or months[0] not in month_tokens:raise MatchedTemporalError("Historical transaction must have exactly one calendar-month token and it must be Jan-Oct")
            severity=d["severity_label"]; items=list(d["items"]); severity_items=[x for x in items if x.startswith("SEVERITY_")]
            if len(severity_items)!=1 or severity_items[0]!=f"SEVERITY_{severity}":raise MatchedTemporalError("Historical STEP-11 severity/item mismatch")
            month=int(months[0]); region=d["region"]; year=int(d["source_year"])
            region_counts[region]+=1; severity_counts[(region,severity)]+=1; month_counts[(region,month)]+=1; year_counts[year]+=1
            transactions.append({"source_row_id":rid,"source_year":year,"region":region,"severity":severity,"items":items,"month":month})
        coverage={"source_rows_in_selected_regions_years":base_count,"jan_oct_rows":selected_count,
                  "excluded_missing_non_jan_oct_or_ambiguous_month":base_count-selected_count,
                  "rows_by_year":{str(year):year_counts[year] for year in years},
                  "rows_by_region":{region:region_counts[region] for region in REGIONS},
                  "monthly_rows":[{"region":region,"month":month,"rows":count} for (region,month),count in sorted(month_counts.items())],
                  "eligible_rows_for_matched_window":selected_count}
        return transactions,coverage
    finally:
        if spark is not None:spark.stop()
        shutil.rmtree(event_dir,ignore_errors=True)


def _load_candidates(lock:dict[str,Any],audit_rows:list[dict[str,str]],config:dict[str,Any])->tuple[dict[tuple[str,str],dict[str,Any]],dict[tuple[str,str],list[str]]]:
    audit={(row["fold_id"],row["rule_id"]):row for row in audit_rows}
    if len(audit)!=len(audit_rows):raise MatchedTemporalError("Selection audit has duplicate fold/rule keys")
    candidates={}; methods_by_rule=defaultdict(list)
    if set(lock.get("folds",{}))!=set(config["folds"]):raise MatchedTemporalError("Selection lock fold set mismatch")
    for fold_id,fold in lock["folds"].items():
        groups=validate_locked_fold(fold)
        for method,ids in groups.items():
            for rid in ids:
                key=(fold_id,rid); row=audit.get(key)
                if row is None:raise MatchedTemporalError(f"Locked rule missing from audit: {key}")
                antecedent=json.loads(row["antecedent"]); consequent=json.loads(row["consequent"])
                if canonical_rule_id(antecedent,consequent)!=rid or len(consequent)!=1 or not consequent[0].startswith("SEVERITY_"):
                    raise MatchedTemporalError(f"Invalid frozen locked rule: {key}")
                candidates[key]={"antecedent":antecedent,"consequent":consequent[0],"severity":row["severity_label"]}
                methods_by_rule[key].append(method)
    return candidates,dict(methods_by_rule)


def _score_population(population:list[dict[str,Any]],region:str,candidates:dict[tuple[str,str],dict[str,Any]],fold_id:str,floor:dict[str,Any])->dict[str,dict[str,Any]]:
    rows=[row for row in population if row["region"]==region]
    n=len(rows)
    if n<=0:raise MatchedTemporalError(f"No matched-window transactions for {region}")
    output={}
    for key,rule in candidates.items():
        if key[0]!=fold_id:continue
        ant=set(rule["antecedent"]); rhs=rule["consequent"]; a=y=j=0
        for row in rows:
            items=set(row["items"]); has_a=ant.issubset(items); has_y=rhs in items
            a+=int(has_a);y+=int(has_y);j+=int(has_a and has_y)
        output[key[1]]=evidence_metrics(n,a,y,j,floor)
    return output


def _method_summaries(candidates,methods_by_rule,metrics_by_period,folds):
    summaries=[]; comparison=[]
    for fold_id,region in folds.items():
        method_names=sorted({m for (f,_),methods in methods_by_rule.items() if f==fold_id for m in methods})
        for method in method_names:
            ids=sorted(rid for (f,rid),methods in methods_by_rule.items() if f==fold_id and method in methods)
            by_period={period:[metrics_by_period[period][(fold_id,rid)] for rid in ids] for period in ("historical","2025","2026")}
            row={"fold_id":fold_id,"holdout_region":region,"method":method,"selected_count":len(ids),"k_eff_denominator":len(ids)}
            means={}
            for period,values in by_period.items():
                defined=[value for value in values if value["evaluable"]]
                retained=sum(value["retained"] for value in values)
                row[f"{period}_retained_count"]=retained;row[f"{period}_retention_fraction"]=retained/len(ids) if ids else None
                row[f"{period}_mean_support"]=sum(v["support"] for v in values)/len(values) if values else None
                row[f"{period}_mean_confidence"]=sum(v["confidence"] for v in defined)/len(defined) if defined else None
                row[f"{period}_mean_lift"]=sum(v["lift"] for v in defined)/len(defined) if defined else None
                means[period]=row[f"{period}_retention_fraction"]
            row["retention_delta_2026_minus_2025"]=means["2026"]-means["2025"]
            row["calendar_window_status"]="MATCHED_JAN_OCT"
            summaries.append(row)
            for rid in ids:
                comparison.append({"fold_id":fold_id,"holdout_region":region,"method":method,"rule_id":rid,
                                   "severity":candidates[(fold_id,rid)]["severity"],
                                   **{f"{period}_{field}":metrics_by_period[period][(fold_id,rid)][field]
                                      for period in ("2025","2026") for field in ("n","antecedent_count","consequent_count","joint_count","support","confidence","lift","evidence_qualified","retained","evaluation_status")},
                                   "support_delta_2026_minus_2025":metrics_by_period["2026"][(fold_id,rid)]["support"]-metrics_by_period["2025"][(fold_id,rid)]["support"],
                                   "confidence_delta_2026_minus_2025":(metrics_by_period["2026"][(fold_id,rid)]["confidence"]-metrics_by_period["2025"][(fold_id,rid)]["confidence"]) if metrics_by_period["2026"][(fold_id,rid)]["confidence"] is not None and metrics_by_period["2025"][(fold_id,rid)]["confidence"] is not None else None,
                                   "lift_delta_2026_minus_2025":(metrics_by_period["2026"][(fold_id,rid)]["lift"]-metrics_by_period["2025"][(fold_id,rid)]["lift"]) if metrics_by_period["2026"][(fold_id,rid)]["lift"] is not None and metrics_by_period["2025"][(fold_id,rid)]["lift"] is not None else None,
                                   "retention_changed":metrics_by_period["2025"][(fold_id,rid)]["retained"]!=metrics_by_period["2026"][(fold_id,rid)]["retained"]})
    return summaries,comparison


def _figures(out:Path,comparison,summaries,classes)->list[Path]:
    cache=Path(tempfile.gettempdir())/"bda-matplotlib-cache";cache.mkdir(parents=True,exist_ok=True);os.environ.setdefault("MPLCONFIGDIR",str(cache))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"figure.dpi":180,"font.size":9,"axes.spines.top":False,"axes.spines.right":False})
    paths=[]
    # Paired rule confidence panel, colored by retention transition.
    fig,ax=plt.subplots(figsize=(6.8,6.2))
    states={"retained_both":("#2b8cbe",[]),"lost_2026":("#d7301f",[]),"gained_2026":("#31a354",[]),"retained_neither":("#969696",[])}
    for row in comparison:
        x=row["2025_confidence"];y=row["2026_confidence"]
        if x is None or y is None:continue
        a=str(row["2025_retained"]).lower()=="true";b=str(row["2026_retained"]).lower()=="true"
        group="retained_both" if a and b else "lost_2026" if a and not b else "gained_2026" if b and not a else "retained_neither"
        states[group][1].append((float(x),float(y)))
    for label,(color,points) in states.items():
        if points:ax.scatter([p[0] for p in points],[p[1] for p in points],s=20,alpha=.65,color=color,label=label.replace("_"," "))
    ax.plot([0,1],[0,1],color="#333333",linestyle="--",linewidth=1)
    ax.set(xlim=(0,1),ylim=(0,1),xlabel="Confidence, matched Jan–Oct 2025",ylabel="Confidence, matched Jan–Oct 2026",title="Rule confidence persistence in matched calendar windows")
    ax.grid(alpha=.2);ax.legend(frameon=False,fontsize=8);fig.tight_layout();p=out/"matched_temporal_confidence_2025_2026.png";fig.savefig(p,bbox_inches="tight",dpi=300);plt.close(fig);paths.append(p)
    methods=sorted({r["method"] for r in summaries});
    vals25=[sum(r["2025_retained_count"] for r in summaries if r["method"]==m)/sum(r["selected_count"] for r in summaries if r["method"]==m) for m in methods]
    vals26=[sum(r["2026_retained_count"] for r in summaries if r["method"]==m)/sum(r["selected_count"] for r in summaries if r["method"]==m) for m in methods]
    fig,ax=plt.subplots(figsize=(9,4.8));x=list(range(len(methods)));w=.36
    ax.bar([i-w/2 for i in x],vals25,w,label="2025 Jan–Oct",color="#527da8");ax.bar([i+w/2 for i in x],vals26,w,label="2026 Jan–Oct",color="#d18b32")
    ax.set(xticks=x,xticklabels=[m.replace("_","\n") for m in methods],ylim=(0,1),ylabel="Retained rules / K_eff",title="Matched-window retention by frozen selection method")
    ax.grid(axis="y",alpha=.2);ax.legend(frameon=False);fig.tight_layout();p=out/"matched_method_retention.png";fig.savefig(p,bbox_inches="tight",dpi=300);plt.close(fig);paths.append(p)
    counts=quadrant_counts(classes)
    labels=[x.replace("_","\n").lower() for x in CLASS_BUCKETS];values=[counts[x] for x in CLASS_BUCKETS]
    fig,ax=plt.subplots(figsize=(10,5));colors=["#2b8cbe","#74a9cf","#fdae61","#d73027","#969696"]
    ax.bar(range(len(labels)),values,color=colors);ax.set(xticks=range(len(labels)),xticklabels=labels,ylabel="Unique fold-rule records",title="Spatial × temporal stability under matched Jan–Oct evidence")
    ax.grid(axis="y",alpha=.2)
    for i,v in enumerate(values):ax.text(i,v+max(values+[1])*.01,str(v),ha="center",va="bottom",fontsize=8)
    fig.tight_layout();p=out/"matched_spatial_temporal_quadrants.png";fig.savefig(p,bbox_inches="tight",dpi=300);plt.close(fig);paths.append(p)
    return paths


def run(config_path:Path|str|None=None)->dict[str,Any]:
    config_path=Path(config_path or ROOT/"stability_aware_extension/configs/matched_temporal_v1.json");config=_json(config_path)
    resources=resource_gate(config)
    inputs=config["inputs"]
    selection_root=ROOT/inputs["selection_root"];a_root=ROOT/inputs["temporal_2025_root"];b_root=ROOT/inputs["temporal_2026_root"];c_root=ROOT/inputs["spatial_temporal_root"]
    selection_manifest=_verify_run(selection_root,inputs["selection_run_id"],inputs["selection_manifest_sha256"])
    a_manifest=_verify_run(a_root,inputs["temporal_2025_run_id"],inputs["temporal_2025_manifest_sha256"])
    b_manifest=_verify_run(b_root,inputs["temporal_2026_run_id"],inputs["temporal_2026_manifest_sha256"])
    c_manifest=_verify_run(c_root,inputs["spatial_temporal_run_id"],inputs["spatial_temporal_manifest_sha256"])
    lock_path=selection_root/"selection_lock.json"
    if sha256_file(lock_path)!=inputs["selection_lock_sha256"]:raise MatchedTemporalError("Frozen K=25 selection lock hash mismatch")
    if a_manifest.get("selection_lock_sha256")!=inputs["selection_lock_sha256"] or b_manifest.get("selection_lock_sha256")!=inputs["selection_lock_sha256"]:
        raise MatchedTemporalError("A/B runs are not linked to the frozen primary lock")
    if b_manifest.get("coverage",{}).get("label")!="PARTIAL_YTD_JAN_OCT_2026":raise MatchedTemporalError("2026 artifact does not have the pinned Jan-Oct partial-year label")
    if a_manifest.get("historical_source_id")!=config["source_id"] or b_manifest.get("source_id")!=config["source_id"]:raise MatchedTemporalError("A/B source ID mismatch")
    step11_path=ROOT/config["step11_manifest"]
    if sha256_file(step11_path)!=config["step11_manifest_sha256"]:raise MatchedTemporalError("STEP-11 manifest fingerprint changed")
    step11=_json(step11_path)
    if step11.get("artifact_id")!=config["step11_artifact_id"] or step11.get("source_id")!=config["source_id"]:raise MatchedTemporalError("STEP-11 artifact lineage mismatch")
    for entry in step11.get("data_files",{}).get("transactions",[]):
        if not entry["path"].startswith("items/"):continue
        p=ROOT/step11["outputs"]["transactions"]/entry["path"]
        if not p.is_file() or p.stat().st_size!=entry["size_bytes"] or sha256_file(p)!=entry["sha256"]:raise MatchedTemporalError(f"STEP-11 items fingerprint mismatch: {entry['path']}")
    lock=json.loads(lock_path.read_text(encoding="utf-8"));audit_rows=_read_csv(selection_root/"selection_audit.csv")
    candidates,methods_by_rule=_load_candidates(lock,audit_rows,config)
    if len(candidates)!=190:raise MatchedTemporalError(f"Expected frozen primary fold-rule union 190; observed {len(candidates)}")
    old_a,summary25=_read_temporal_population(a_root/"transactions_2025_eligible.csv","2025",config)
    old_b,summary26=_read_temporal_population(b_root/"transactions_2026_eligible.csv","2026",config)
    if a_manifest.get("population",{}).get("rows")!=5178 or b_manifest.get("population",{}).get("rows")!=3854:raise MatchedTemporalError("Original full-year/YTD outputs do not match their verified parent populations")
    historical,hist_audit=_historical_month_window(config,step11)
    if not historical:raise MatchedTemporalError("No historical Jan-Oct transactions found")
    coverage_by_period={
        "historical":{region:{month:0 for month in config["periods"]["historical"]["months"]} for region in REGIONS},
        "2025":{region:{month:0 for month in config["periods"]["2025"]["months"]} for region in REGIONS},
        "2026":{region:{month:0 for month in config["periods"]["2026"]["months"]} for region in REGIONS},
    }
    for period,pop in (("historical",historical),("2025",old_a),("2026",old_b)):
        for row in pop:coverage_by_period[period][row["region"]][row["month"]]+=1
    monthsets={p:{r:{m for m,n in bymonth.items() if n>0} for r,bymonth in byregion.items()} for p,byregion in coverage_by_period.items()}
    expected_months=set(range(1,11))
    if any(monthsets[p][r]!=expected_months for p in monthsets for r in REGIONS):raise MatchedTemporalError("At least one province-period lacks one or more observed Jan-Oct months")
    audit_map={(row["fold_id"],row["rule_id"]):row for row in audit_rows}
    spatial_rows=_read_csv(c_root/"rule_classifications.csv");spatial_map={(r["fold_id"],r["rule_id"]):r for r in spatial_rows}
    if len(spatial_map)!=190 or set(spatial_map)!=set(candidates):raise MatchedTemporalError("Prior C spatial classifications do not align with the frozen K=25 rule union")
    populations={"historical":historical,"2025":old_a,"2026":old_b};metrics_by_period={};rule_metrics=[]
    for period,pop in populations.items():
        period_map={}
        for fold_id,region in config["folds"].items():
            regional_candidates={key:value for key,value in candidates.items() if key[0]==fold_id}
            scored=_score_population(pop,region,regional_candidates,fold_id,config["metrics"])
            for rid,value in scored.items():
                key=(fold_id,rid);period_map[key]=value;ar=audit_map[key]
                rule_metrics.append({"period":period,"period_label":config["periods"][period]["label"],"fold_id":fold_id,"holdout_region":region,"rule_id":rid,"severity":ar["severity_label"],**value})
        metrics_by_period[period]=period_map
    comparison=[];classifications=[];insufficient=[]
    for key,rule in sorted(candidates.items()):
        fold_id,rid=key;region=config["folds"][fold_id];hist=metrics_by_period["historical"][key];m25=metrics_by_period["2025"][key];m26=metrics_by_period["2026"][key]
        temp=classify_temporal({"historical":hist,"2025":m25,"2026":m26},config["stability"]["confidence_range_max_inclusive"])
        spatial=spatial_map[key]["spatial_state"];quadrant,status=combine_axes(spatial,temp["state"])
        ar=audit_map[key]
        row={"fold_id":fold_id,"holdout_region":region,"rule_id":rid,"severity":ar["severity_label"],"antecedent":ar["antecedent"],"consequent":ar["consequent"],
             "primary_methods":";".join(sorted(methods_by_rule[key])),"spatial_state":spatial,"temporal_state":temp["state"],"temporal_reason":temp["reason"],
             "temporal_confidence_range":temp["confidence_range"],"temporal_minimum_lift":temp["minimum_lift"],"quadrant":quadrant,"classification_status":status}
        classifications.append(row)
        if status!="CLASSIFIED":insufficient.append(row.copy())
        comparison.append({"fold_id":fold_id,"holdout_region":region,"rule_id":rid,"severity":ar["severity_label"],
                           "methods":";".join(sorted(methods_by_rule[key])),"spatial_state":spatial,"temporal_state":temp["state"],"quadrant":quadrant,
                           **{f"{p}_{f}":metrics_by_period[p][key][f] for p in ("historical","2025","2026") for f in ("n","antecedent_count","consequent_count","joint_count","support","confidence","lift","evidence_qualified","retained","evaluation_status")},
                           "support_delta_2026_minus_2025":m26["support"]-m25["support"],
                           "confidence_delta_2026_minus_2025":m26["confidence"]-m25["confidence"] if m26["confidence"] is not None and m25["confidence"] is not None else None,
                           "lift_delta_2026_minus_2025":m26["lift"]-m25["lift"] if m26["lift"] is not None and m25["lift"] is not None else None,
                           "retention_changed":m25["retained"]!=m26["retained"]})
    method_summaries,method_rule_comparison=_method_summaries(candidates,methods_by_rule,metrics_by_period,config["folds"])
    bucket_counts=[];membership_counts=[]
    for fold_id in config["folds"]:
        for severity in SEVERITIES:
            rs=[r for r in classifications if r["fold_id"]==fold_id and r["severity"]==severity]
            for bucket in CLASS_BUCKETS:bucket_counts.append({"fold_id":fold_id,"severity":severity,"classification":bucket,"unique_rule_count":sum(r["quadrant"]==bucket for r in rs) if bucket in QUADRANTS else sum(r["classification_status"]!="CLASSIFIED" for r in rs)})
        method_names=sorted({m for (f,_),v in methods_by_rule.items() if f==fold_id for m in v})
        for method in method_names:
            for severity in SEVERITIES:
                rs=[r for r in classifications if r["fold_id"]==fold_id and r["severity"]==severity and method in r["primary_methods"].split(";")]
                for bucket in CLASS_BUCKETS:membership_counts.append({"fold_id":fold_id,"method":method,"severity":severity,"classification":bucket,"rule_membership_count":sum(r["quadrant"]==bucket for r in rs) if bucket in QUADRANTS else sum(r["classification_status"]!="CLASSIFIED" for r in rs)})
    population_rows=[]
    for period,summary in (("historical",hist_audit),("2025",summary25),("2026",summary26)):
        for region in REGIONS:
            for severity in SEVERITIES:
                if period=="historical":
                    count=sum(1 for r in historical if r["region"]==region and r["severity"]==severity)
                else:count=summary["severity_by_region"][region][severity]
                population_rows.append({"period":period,"period_label":config["periods"][period]["label"],"region":region,"severity":severity,"rows":count,
                                        "calendar_months":"1-10"})
    config_sha=sha256_file(config_path);code_sha=sha256_file(Path(__file__))
    fingerprint=hashlib.sha256("".join(sorted(inputs[k] for k in inputs if k.endswith("_manifest_sha256"))).encode()).hexdigest()
    run_id=f"matched-temporal-v1-{config['source_id'][:12]}-inputs-{fingerprint[:10]}-cfg-{config_sha[:10]}-code-{code_sha[:10]}"
    out=ROOT/config["output_root"]/run_id
    if out.exists():raise MatchedTemporalError(f"Refusing to overwrite matched-window branch: {out}")
    out.mkdir(parents=True)
    try:
        _write_csv(out/"matched_period_population.csv",population_rows)
        _write_csv(out/"matched_rule_metrics.csv",rule_metrics)
        _write_csv(out/"matched_rule_comparison_2025_2026.csv",comparison)
        _write_csv(out/"matched_method_summary.csv",method_summaries)
        _write_csv(out/"matched_method_rule_comparison.csv",method_rule_comparison)
        _write_csv(out/"spatial_temporal_classifications.csv",classifications)
        _write_csv(out/"quadrant_counts_by_fold_severity.csv",bucket_counts)
        _write_csv(out/"quadrant_membership_counts_by_fold_method_severity.csv",membership_counts)
        _write_csv(out/"insufficient_evidence.csv",insufficient)
        audit_payload={"status":"PASS","calendar_window":{"2025":"2025-01-01/2025-10-31","2026":"2026-01-01/2026-10-31","historical":"pooled 2020-2024, calendar months 1-10"},
                       "matched_months":[1,2,3,4,5,6,7,8,9,10],"population":{"2025":summary25,"2026":summary26,"historical":hist_audit},
                       "frozen_selection_run_id":inputs["selection_run_id"],"selection_lock_sha256":inputs["selection_lock_sha256"],
                       "original_A_B_artifacts_modified":False,"thresholds_retuned":False,"method_or_rule_selection_changed":False,
                       "limitations":["Historical reference is pooled 2020-2024 STEP-11 transaction data selected by exact month tokens.",
                                       "2026 remains PARTIAL_YTD_JAN_OCT_2026; acquisition timestamp and source cutoff are not verified.",
                                       "Temporal quadrants are descriptive and no statistical significance is inferred."]}
        _write_json(out/"matched_window_audit.json",audit_payload)
        figures=_figures(out,comparison,method_summaries,classifications)
        output_files=sorted(p for p in out.iterdir() if p.is_file())
        outputs=[{"path":p.name,"size_bytes":p.stat().st_size,"sha256":sha256_file(p)} for p in output_files]
        counts=Counter(row["quadrant"] if row["quadrant"] else "INSUFFICIENT_EVIDENCE" for row in classifications)
        manifest={"status":"PASS","experiment":"MATCHED_JAN_OCT_2025_VS_2026_AND_SPATIAL_TEMPORAL_CLASSIFICATION","step_id":"BDA-EXT-TEMP-STEP-04",
                  "run_id":run_id,"config_sha256":config_sha,"code_sha256":code_sha,"source_id":config["source_id"],"step11_artifact_id":config["step11_artifact_id"],
                  "input_run_ids":{k:v for k,v in inputs.items() if k.endswith("_run_id")},"input_manifest_sha256s":{k:v for k,v in inputs.items() if k.endswith("_manifest_sha256")},
                  "selection_lock_sha256":inputs["selection_lock_sha256"],"calendar_window":{"start_month_day":"01-01","end_month_day":"10-31","years":[2025,2026],"matched_months":[1,2,3,4,5,6,7,8,9,10]},
                  "historical_reference":{"years":config["periods"]["historical"]["years"],"months":[1,2,3,4,5,6,7,8,9,10],"counts":hist_audit},
                  "population":{"2025":summary25,"2026":summary26},"selected_fold_rule_count":len(classifications),"classification_counts":dict(counts),
                  "policies":{"metrics":config["metrics"],"temporal_confidence_range_max_inclusive":config["stability"]["confidence_range_max_inclusive"],"primary_methods_group":METHOD_GROUP},
                  "resource_observations":{"engine":"PySpark STEP-11 Parquet month-token filter + Python bounded rule scoring/figures","spark_master":"local[2]","driver_memory":"2g","shuffle_partitions":4,"driver_row_cap":config["historical_spark"]["max_driver_rows"],**resources,"no_a_or_b_output_overwrite":True},
                  "validation":{"source_manifest_outputs":"PASS","frozen_lock":"PASS","A_B_outputs":"PASS","previous_spatial_classifications":"PASS","matched_date_windows":"PASS","population_gates":"PASS","metric_contingencies":"PASS","temporal_quadrants":"PASS"},"outputs":outputs}
        _write_json(out/"run_manifest.json",manifest)
        for ent in outputs:
            p=out/ent["path"]
            if p.stat().st_size!=ent["size_bytes"] or sha256_file(p)!=ent["sha256"]:raise MatchedTemporalError(f"Output fingerprint check failed: {ent['path']}")
        return {"run_id":run_id,"output_dir":out,"manifest":manifest,"figures":len(figures),"matched_2025":summary25["rows"],"matched_2026":summary26["rows"],"classified":sum(v for k,v in counts.items() if k in QUADRANTS),"insufficient":counts["INSUFFICIENT_EVIDENCE"]}
    except Exception:
        shutil.rmtree(out,ignore_errors=True);raise


def main()->int:
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--config",type=Path,default=None);args=parser.parse_args()
    try:
        result=run(args.config);print("STATUS=PASS");print(f"RUN_ID={result['run_id']}");print(f"OUTPUT_DIR={result['output_dir']}")
        print(f"MATCHED_2025_ROWS={result['matched_2025']}");print(f"MATCHED_2026_ROWS={result['matched_2026']}")
        print(f"RULES={result['manifest']['selected_fold_rule_count']}")
        print(f"QUADRANT_CLASSIFIED={result['classified']}");print(f"INSUFFICIENT_EVIDENCE={result['insufficient']}");print(f"FIGURES={result['figures']}")
        return 0
    except Exception as exc:print("STATUS=FAIL");print(f"ERROR={type(exc).__name__}: {exc}");return 1


if __name__=="__main__":raise SystemExit(main())
