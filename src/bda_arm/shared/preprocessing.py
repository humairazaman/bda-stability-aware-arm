"""Independent, provenance-preserving paper preprocessing with explicit gates."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import resource
import shutil
import sys
import tempfile
import time
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from pathlib import Path
from typing import Any, Iterable

from bda_arm.shared.artifacts import (
    EXPECTED_YEARS,
    ManifestError,
    inventory_sources,
    load_manifest,
    verify_manifest_sources,
)
from bda_arm.shared.ingestion import EXPECTED_SOURCE_ID, sha256_file

PAPER_TOTALS = {
    "BANGKOK": {"FATAL": 208, "MAJOR": 255, "MINOR": 11207, "TOTAL": 11670},
    "CHONBURI": {"FATAL": 292, "MAJOR": 266, "MINOR": 6344, "TOTAL": 6902},
    "NAKHON_RATCHASIMA": {"FATAL": 549, "MAJOR": 312, "MINOR": 4604, "TOTAL": 5465},
}
FACTOR_ORDER = ("time", "road", "month", "vehicle", "location", "collision", "cause", "weather")
_COUNT_PATTERN = re.compile(r"^[0-9]+$")
_CLOCK_PATTERN = re.compile(r"^(\d{1,2}):(\d{2})(?::(\d{2}))?$")
_DATE_DMY_PATTERN = re.compile(r"^\d{1,2}/\d{1,2}/\d{4}$")
_DATE_ISO_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")


class PreprocessingError(RuntimeError):
    """Raised when source, configuration, or output invariants fail."""


def strict_nonnegative_count(value: Any) -> int | None:
    """Parse a count without trimming, coercion, or treating blanks as zero."""
    if not isinstance(value, str) or not _COUNT_PATTERN.fullmatch(value):
        return None
    return int(value)


def classify_severity(fatalities: Any, serious: Any, minor: Any) -> tuple[str | None, str, bool, bool]:
    """Apply the frozen independent priority only to complete count triples."""
    counts = tuple(strict_nonnegative_count(value) for value in (fatalities, serious, minor))
    if any(value is None for value in counts):
        return None, "incomplete_or_invalid_outcome_counts", False, False
    fatal, major, slight = counts
    mixed_fatal = bool(fatal and (major or slight))
    mixed_injury = bool(not fatal and major and slight)
    if fatal:
        label = "FATAL"
    elif major:
        label = "MAJOR"
    else:
        label = "MINOR"
    return label, "classified_complete_counts", mixed_fatal, mixed_injury


def parse_occurrence_date(value: Any, year: int) -> tuple[int | None, str, str | None]:
    """Parse only profiled D/M/YYYY, ISO dates, and 2024 Excel date serials."""
    if not isinstance(value, str) or value == "":
        return None, "missing", None
    try:
        if _DATE_DMY_PATTERN.fullmatch(value):
            parsed = datetime.strptime(value, "%d/%m/%Y").date()
        elif _DATE_ISO_PATTERN.fullmatch(value):
            parsed = date.fromisoformat(value)
        elif year == 2024 and re.fullmatch(r"\d+(?:\.0+)?", value):
            serial = Decimal(value)
            if serial != serial.to_integral_value() or serial < 1:
                return None, "invalid_excel_serial", None
            parsed = date(1899, 12, 30) + timedelta(days=int(serial))
        else:
            return None, "unsupported_date_representation", None
    except (ValueError, OverflowError, InvalidOperation):
        return None, "invalid_date", None
    if parsed.year != year:
        return None, "filename_year_mismatch", parsed.isoformat()
    return parsed.month, "valid", parsed.isoformat()


def parse_time_bin(value: Any) -> tuple[str | None, str, int | None]:
    """Map a validated clock/Excel day-fraction to frozen minute-level T bins."""
    if not isinstance(value, str) or value == "":
        return None, "missing", None
    minute_of_day: int
    match = _CLOCK_PATTERN.fullmatch(value)
    if match:
        hour, minute = int(match.group(1)), int(match.group(2))
        second = int(match.group(3) or 0)
        if minute > 59 or second > 59 or hour > 24 or (hour == 24 and (minute or second)):
            return None, "invalid_clock", None
        minute_of_day = hour * 60 + minute
    elif re.fullmatch(r"(?:0(?:\.\d+)?|1(?:\.0+)?)", value):
        try:
            total = Decimal(value) * Decimal(1440)
            nearest = int(total.quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        except InvalidOperation:
            return None, "invalid_excel_time_fraction", None
        if abs(total - Decimal(nearest)) > Decimal("0.001"):
            return None, "subminute_excel_time_unresolved", None
        minute_of_day = nearest
        if minute_of_day > 1440:
            return None, "invalid_excel_time_fraction", None
    else:
        return None, "unsupported_time_representation", None
    for index, (start, end) in enumerate(((0, 180), (181, 360), (361, 540), (541, 720),
                                          (721, 900), (901, 1080), (1081, 1260), (1261, 1440)), start=1):
        if start <= minute_of_day <= end:
            return f"TIME_T{index}", "valid", minute_of_day
    return None, "outside_time_bins", minute_of_day


def identity_category_token(factor: str, raw_value: str) -> str:
    """Return a deterministic feature-prefixed identity token for an exact raw label."""
    if not factor or raw_value == "":
        raise PreprocessingError("Identity tokens require a nonempty factor and raw value")
    digest = hashlib.sha256(f"{factor}\0{raw_value}".encode("utf-8")).hexdigest()[:16]
    return f"{factor.upper()}_RAW_{digest}"


def map_raw_category(factor: str, raw_value: Any, direct_values: dict[str, str] | None = None) -> str | None:
    if raw_value is None or raw_value == "":
        return None
    direct_values = direct_values or {}
    return direct_values.get(raw_value) or identity_category_token(factor, raw_value)


def build_items(category_tokens: dict[str, str | None], severity: str | None) -> list[str]:
    """Create sorted distinct predictor items plus one class token when labeled."""
    items = {token for token in category_tokens.values() if token}
    if severity:
        items.add(f"SEVERITY_{severity}")
    return sorted(items)


def one_hot_values(tokens: dict[str, str | None], vocabulary: Iterable[str]) -> dict[str, int]:
    active = {token for token in tokens.values() if token}
    vocab = list(vocabulary)
    if len(vocab) != len(set(vocab)):
        raise PreprocessingError("Vocabulary tokens must be unique")
    return {token: int(token in active) for token in vocab}


def _read_json_config(path: Path | str) -> tuple[dict[str, Any], bytes]:
    config_path = Path(path)
    try:
        content = config_path.read_bytes()
        return json.loads(content.decode("utf-8")), content
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PreprocessingError(f"Cannot read JSON-compatible YAML {config_path}: {exc}") from exc


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def _write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _spark_types():
    try:
        from pyspark.sql.types import BooleanType, IntegerType, StringType, StructField, StructType
    except ImportError as exc:
        raise PreprocessingError("Existing PySpark is required for Parquet preprocessing; no package was installed") from exc
    severity_schema = StructType([
        StructField("severity", StringType(), True),
        StructField("severity_status", StringType(), False),
        StructField("mixed_fatal", BooleanType(), False),
        StructField("mixed_injury", BooleanType(), False),
    ])
    date_schema = StructType([
        StructField("month_token", StringType(), True),
        StructField("date_status", StringType(), False),
        StructField("parsed_date", StringType(), True),
    ])
    time_schema = StructType([
        StructField("time_token", StringType(), True),
        StructField("time_status", StringType(), False),
        StructField("minute_of_day", IntegerType(), True),
    ])
    return severity_schema, date_schema, time_schema


def _mem_available_gib() -> float | None:
    try:
        for line in Path("/proc/meminfo").read_text(encoding="ascii").splitlines():
            if line.startswith("MemAvailable:"):
                return round(int(line.split()[1]) / 1024 / 1024, 3)
    except (OSError, ValueError):
        return None
    return None


def _rss_max_mib() -> float:
    # Linux reports ru_maxrss in KiB.
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 2)


def _proc_rss_mib(pid: int | None) -> float | None:
    if pid is None:
        return None
    try:
        for line in Path(f"/proc/{pid}/status").read_text(encoding="ascii").splitlines():
            if line.startswith("VmRSS:"):
                return round(int(line.split()[1]) / 1024, 2)
    except (OSError, ValueError, IndexError):
        return None
    return None


def _output_files(root: Path) -> list[dict[str, Any]]:
    found: list[dict[str, Any]] = []
    for path in sorted(item for item in root.rglob("*") if item.is_file()):
        if path.name.startswith(".") or path.suffix == ".crc":
            continue
        digest, size = sha256_file(path)
        found.append({"path": path.relative_to(root).as_posix(), "size_bytes": size, "sha256": digest})
    return found


def create_preprocessing_artifacts(
    manifest_path: Path | str = "artifacts/manifests/raw_sources.json",
    schema_path: Path | str = "configs/data_schema.yaml",
    mapping_path: Path | str = "configs/category_mappings.yaml",
    canonical_root: Path | str = "data/canonical",
    output_roots: dict[str, Path | str] | None = None,
) -> dict[str, Path]:
    """Create provincial, categorical, item-array and one-hot audit artifacts."""
    started = time.monotonic()
    mem_start = _mem_available_gib()
    source_manifest = load_manifest(manifest_path)
    if source_manifest.get("source_id") != EXPECTED_SOURCE_ID:
        raise PreprocessingError("Current source ID differs from the verified S16 source snapshot")
    try:
        verify_manifest_sources(source_manifest)
        inventory = inventory_sources(Path(source_manifest["sources"][0]["relative_path"]).parent)
    except ManifestError as exc:
        raise PreprocessingError(f"Raw source manifest verification failed: {exc}") from exc
    if inventory["source_id"] != source_manifest["source_id"]:
        raise PreprocessingError("Raw source inventory changed from the S16 manifest")
    schema, schema_bytes = _read_json_config(schema_path)
    mapping, mapping_bytes = _read_json_config(mapping_path)
    if mapping.get("source_id") != source_manifest["source_id"] or schema.get("source_id") != source_manifest["source_id"]:
        raise PreprocessingError("Schema/mapping source ID does not match the verified source manifest")
    if mapping.get("canonical_schema_id") != schema.get("schema_id"):
        raise PreprocessingError("Category mapping references a different canonical schema")
    if tuple(mapping.get("regions", {}).values()) != ("BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA"):
        raise PreprocessingError("Three exact target provinces must be mapped explicitly")

    implementation_sha, _ = sha256_file(Path(__file__))
    schema_sha = hashlib.sha256(schema_bytes).hexdigest()
    mapping_sha = hashlib.sha256(mapping_bytes).hexdigest()
    artifact_id = (
        f"source-{source_manifest['source_id']}__{mapping['mapping_id']}-"
        f"{schema_sha[:8]}-{mapping_sha[:8]}-{implementation_sha[:8]}"
    )
    roots = output_roots or {
        "provincial": Path("data/provincial"),
        "categorical": Path("data/categorical"),
        "transactions": Path("data/transactions"),
        "results": Path("results/paper_preprocessing"),
        "visualizations": Path("visualizations/paper_preprocessing"),
        "manifests": Path("artifacts/manifests"),
    }
    roots = {key: Path(value) for key, value in roots.items()}
    finals = {
        "provincial": roots["provincial"] / artifact_id,
        "categorical": roots["categorical"] / artifact_id,
        "transactions": roots["transactions"] / artifact_id,
        "results": roots["results"] / artifact_id,
        "visualizations": roots["visualizations"] / artifact_id,
        "manifest": roots["manifests"] / f"paper_input_{artifact_id}.json",
    }
    existing = [str(path) for path in finals.values() if path.exists()]
    if existing:
        raise PreprocessingError(f"Versioned output already exists; refusing overwrite: {existing}")
    for parent in roots.values():
        parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".bda-step11-", dir=Path("data")))

    try:
        from pyspark.sql import SparkSession, functions as F, types as T

        spark = (SparkSession.builder.appName("bda-s17-s25-paper-preprocessing")
                 .master("local[2]").config("spark.driver.memory", "2g")
                 .config("spark.sql.shuffle.partitions", "4")
                 .config("spark.sql.files.maxPartitionBytes", str(16 * 1024 * 1024))
                 .config("spark.ui.enabled", "false").getOrCreate())
        spark.sparkContext.setLogLevel("WARN")
        java_pid = None
        java_rss_mib = None
        try:
            canonical_dirs = sorted(Path(canonical_root).glob("*0dab0e1479f9-53fdad77"))
            if len(canonical_dirs) != 1:
                raise PreprocessingError(f"Expected one final S16 canonical artifact; found {len(canonical_dirs)}")
            canonical_path = canonical_dirs[0]
            canonical_manifest = json.loads((canonical_path / "artifact_manifest.json").read_text(encoding="utf-8"))
            if canonical_manifest.get("source_id") != source_manifest["source_id"] or canonical_manifest.get("schema_id") != schema["schema_id"]:
                raise PreprocessingError("Final S16 canonical manifest does not match current source/schema")
            if canonical_manifest.get("validation_status") != "VERIFIED":
                raise PreprocessingError("S16 canonical artifact is not structurally verified")

            raw_type = T.MapType(T.StringType(), T.StringType(), valueContainsNull=True)
            base = spark.read.parquet(str(canonical_path / "canonical_records"))
            if base.count() != 149906:
                raise PreprocessingError("S16 Parquet total differs from its verified 149,906 records")
            base = base.withColumn("_raw", F.from_json("raw_fields_json", raw_type))
            region_expr = F.create_map(*sum(([F.lit(k), F.lit(v)] for k, v in mapping["regions"].items()), []))
            base = base.withColumn("region", F.element_at(region_expr, F.col("province_source")))
            selected = base.where(F.col("region").isNotNull())
            selected_count = selected.count()
            if selected_count == 0:
                raise PreprocessingError("No rows matched the three exact Thai province labels")

            prov_counts = [row.asDict() for row in selected.groupBy("source_year", "region").count().orderBy("source_year", "region").collect()]
            all_province_counts = [row.asDict() for row in base.groupBy("source_year", "province_source").count().orderBy("source_year", F.desc("count")).collect()]
            selected.write.mode("errorifexists").parquet(str(stage / "provincial_records"))

            severity_schema, date_schema, time_schema = _spark_types()
            severity_udf = F.udf(classify_severity, severity_schema)
            date_udf = F.udf(parse_occurrence_date, date_schema)
            time_udf = F.udf(parse_time_bin, time_schema)
            categorical = selected
            factor_raw_columns: dict[str, str] = {}
            factor_category_columns: dict[str, str] = {}

            for factor in FACTOR_ORDER:
                definition = mapping["factors"][factor]
                raw_name = f"raw_{factor}"
                header_by_year = definition["source_columns_by_year"]
                expr = F.lit(None).cast("string")
                for year_key, header in header_by_year.items():
                    if header is not None:
                        expr = F.when(F.col("source_year") == int(year_key), F.col("_raw").getItem(header)).otherwise(expr)
                categorical = categorical.withColumn(raw_name, expr)
                factor_raw_columns[factor] = raw_name

            categorical = categorical.withColumn("_date_parse", date_udf(F.col("raw_month"), F.col("source_year")))
            categorical = categorical.withColumn("_time_parse", time_udf(F.col("raw_time")))
            categorical = categorical.withColumn("_severity_parse", severity_udf(
                F.col("fatality_count_source"), F.col("serious_injury_count_source"), F.col("minor_injury_count_source")))
            categorical = (categorical
                .withColumn("occurrence_month", F.col("_date_parse.month_token"))
                .withColumn("month_parse_status", F.col("_date_parse.date_status"))
                .withColumn("parsed_occurrence_date", F.col("_date_parse.parsed_date"))
                .withColumn("time_period", F.col("_time_parse.time_token"))
                .withColumn("time_parse_status", F.col("_time_parse.time_status"))
                .withColumn("minute_of_day", F.col("_time_parse.minute_of_day"))
                .withColumn("severity_label", F.col("_severity_parse.severity"))
                .withColumn("severity_status", F.col("_severity_parse.severity_status"))
                .withColumn("mixed_fatal_outcomes", F.col("_severity_parse.mixed_fatal"))
                .withColumn("mixed_injury_outcomes", F.col("_severity_parse.mixed_injury")))

            factor_raw_columns["time"] = "raw_time"
            factor_raw_columns["month"] = "raw_month"
            direct_config = {key: value.get("values", {}) for key, value in mapping["factors"].items()}
            for factor in FACTOR_ORDER:
                category_col = f"category_{factor}"
                if factor == "time":
                    category_expr = F.col("time_period")
                elif factor == "month":
                    category_expr = F.col("occurrence_month")
                else:
                    direct_values = direct_config[factor]
                    direct_expr = F.create_map(*sum(([F.lit(k), F.lit(v)] for k, v in direct_values.items()), [])) if direct_values else F.create_map(F.lit("__none__"), F.lit("__none__"))
                    raw_col = F.col(factor_raw_columns[factor])
                    identity_udf = F.udf(lambda raw, name=factor: map_raw_category(name, raw), T.StringType())
                    identity_token = identity_udf(raw_col)
                    category_expr = F.when(raw_col.isNull() | (raw_col == ""), F.lit(None).cast("string")) \
                        .otherwise(F.coalesce(F.element_at(direct_expr, raw_col), identity_token))
                categorical = categorical.withColumn(category_col, category_expr)
                factor_category_columns[factor] = category_col

            missing_pairs = []
            for factor in FACTOR_ORDER:
                missing_pairs.extend([F.lit(factor), F.col(factor_raw_columns[factor]).isNull() | (F.col(factor_raw_columns[factor]) == "")])
            categorical = categorical.withColumn("missing_factors_json", F.to_json(F.create_map(*missing_pairs)))

            outcome_values = [F.udf(strict_nonnegative_count, T.LongType())(F.col(name)) for name in (
                "fatality_count_source", "serious_injury_count_source", "minor_injury_count_source")]
            categorical = (categorical
                .withColumn("fatalities_count", outcome_values[0])
                .withColumn("serious_injury_count", outcome_values[1])
                .withColumn("minor_injury_count", outcome_values[2]))
            categorical = categorical.withColumn(
                "transaction_eligible",
                (F.col("severity_label").isNotNull())
                & (F.col("source_year") >= 2020)
                & (F.col("time_parse_status").isin("valid", "missing"))
                & (F.col("month_parse_status").isin("valid", "missing"))
                & F.col("category_road").isNotNull()
                & F.col("category_vehicle").isNotNull()
            )
            transaction_rows = categorical.where(F.col("transaction_eligible"))
            transaction_count = transaction_rows.count()
            if transaction_count == 0:
                raise PreprocessingError("No complete-severity records passed the independent transaction gate")

            vocabulary_rows = []
            for factor, category_col in factor_category_columns.items():
                values = [row[category_col] for row in transaction_rows.select(category_col).where(F.col(category_col).isNotNull()).distinct().collect()]
                raw_rows = transaction_rows.select(category_col, factor_raw_columns[factor]).where(F.col(category_col).isNotNull()).distinct().collect()
                raw_by_token = {row[category_col]: row[factor_raw_columns[factor]] for row in raw_rows}
                for token in values:
                    vocabulary_rows.append({
                        "token": token,
                        "factor": factor,
                        "raw_value": raw_by_token.get(token),
                        "mapping_mode": mapping["factors"][factor]["mapping"],
                        "claim_level": mapping["claim_level"],
                    })
            vocabulary_rows = sorted(vocabulary_rows, key=lambda item: (item["factor"], item["token"]))
            vocab_tokens = [item["token"] for item in vocabulary_rows]
            if len(vocab_tokens) != len(set(vocab_tokens)):
                raise PreprocessingError("Feature-prefixed category tokens collide")
            _write_json(stage / "vocabulary.json", {
                "vocabulary_version": 1,
                "mapping_id": mapping["mapping_id"],
                "claim_level": mapping["claim_level"],
                "feature_count": len(vocab_tokens),
                "features": vocabulary_rows,
                "severity_tokens": ["SEVERITY_FATAL", "SEVERITY_MAJOR", "SEVERITY_MINOR"],
                "severity_in_X": False,
            })

            item_exprs = [F.col(factor_category_columns[factor]) for factor in FACTOR_ORDER]
            item_exprs.append(F.concat(F.lit("SEVERITY_"), F.col("severity_label")))
            items = (transaction_rows
                .withColumn("items", F.array_sort(F.array_distinct(F.filter(F.array(*item_exprs), lambda x: x.isNotNull()))))
                .select("source_id", "source_row_id", "source_event_id", "source_year", "source_filename", "source_record_number",
                        "region", "severity_label", "missing_factors_json", "items"))
            items.write.mode("errorifexists").parquet(str(stage / "items"))

            x_expressions = [
                F.when(F.col(category_col) == token, F.lit(1)).otherwise(F.lit(0)).cast("integer").alias(f"X_{token}")
                for factor, category_col in factor_category_columns.items() for token in sorted({row["token"] for row in vocabulary_rows if row["factor"] == factor})
            ]
            onehot = transaction_rows.select(
                "source_id", "source_row_id", "source_event_id", "source_year", "source_filename", "source_record_number",
                "region", F.col("severity_label").alias("y"), "missing_factors_json",
                *[F.col(factor_category_columns[factor]).alias(f"category_{factor}") for factor in FACTOR_ORDER],
                *x_expressions,
            )
            onehot.write.mode("errorifexists").parquet(str(stage / "onehot"))

            # Validate equal record populations and one-hot/item-array reconstruction.
            items_read = spark.read.parquet(str(stage / "items"))
            onehot_read = spark.read.parquet(str(stage / "onehot"))
            items_count, onehot_count = items_read.count(), onehot_read.count()
            if items_count != transaction_count or onehot_count != transaction_count:
                raise PreprocessingError("Item-array and one-hot row counts do not match the eligible population")
            item_ids = items_read.select("source_row_id")
            onehot_ids = onehot_read.select("source_row_id")
            if item_ids.distinct().count() != items_count or onehot_ids.distinct().count() != onehot_count:
                raise PreprocessingError("Source-row transaction IDs are not unique within the materialized population")
            if item_ids.subtract(onehot_ids).limit(1).count() or onehot_ids.subtract(item_ids).limit(1).count():
                raise PreprocessingError("Item-array and one-hot source-row IDs differ")
            bit_columns = [name for name in onehot_read.columns if name.startswith("X_")]
            invalid_bits = onehot_read.where(F.exists(
                F.array(*[F.col(name) for name in bit_columns]), lambda value: ~value.isin(0, 1)
            )).limit(1).count() if bit_columns else 0
            if invalid_bits:
                raise PreprocessingError("One-hot matrix contains a non-binary feature")
            for factor, category_col in factor_category_columns.items():
                factor_tokens = [row["token"] for row in vocabulary_rows if row["factor"] == factor]
                active_count = sum((F.col(f"X_{token}") for token in factor_tokens), F.lit(0)) if factor_tokens else F.lit(0)
                bad = onehot_read.where(
                    (F.col(f"category_{factor}").isNull() & (active_count != 0))
                    | (F.col(f"category_{factor}").isNotNull() & (active_count != 1))
                ).limit(1).count()
                if bad:
                    raise PreprocessingError(f"Factor cardinality/missingness invariant failed: {factor}")
            reconstructed = onehot_read.select("source_row_id", "y", F.array_sort(F.array_distinct(F.filter(F.concat(
                F.array(*[F.when(F.col(f"X_{token}") == 1, F.lit(token)) for token in vocab_tokens]),
                F.array(F.concat(F.lit("SEVERITY_"), F.col("y"))),
            ), lambda x: x.isNotNull()))).alias("items_expected"))
            parity = items_read.select("source_row_id", F.col("items").alias("items_actual")).join(reconstructed, "source_row_id")
            parity_mismatch = parity.where(F.col("items_actual") != F.col("items_expected")).limit(1).count()
            if parity_mismatch:
                raise PreprocessingError("One-hot features do not reconstruct the corresponding item arrays")

            provincial_counts = [row.asDict() for row in selected.groupBy("region").count().orderBy("region").collect()]
            severity_rows = [row.asDict() for row in categorical.groupBy("region", "source_year", "severity_label", "severity_status").count().orderBy("region", "source_year", "severity_label").collect()]
            class_balance = [row.asDict() for row in transaction_rows.groupBy("region", "severity_label").count().orderBy("region", "severity_label").collect()]
            person_aggregates = categorical.groupBy("region").agg(
                F.sum("fatalities_count").alias("local_fatalities_people"),
                F.sum("serious_injury_count").alias("local_serious_injuries_people"),
                F.sum("minor_injury_count").alias("local_minor_injuries_people"),
                F.sum(F.col("fatalities_count").isNotNull().cast("long")).alias("rows_with_valid_fatality_count"),
                F.sum(F.col("serious_injury_count").isNotNull().cast("long")).alias("rows_with_valid_serious_count"),
                F.sum(F.col("minor_injury_count").isNotNull().cast("long")).alias("rows_with_valid_minor_count"),
            ).collect()
            time_quality = [row.asDict() for row in categorical.groupBy("source_year", "time_parse_status", "month_parse_status").count().orderBy("source_year", "time_parse_status", "month_parse_status").collect()]
            missing_quality = []
            for factor, category_col in factor_category_columns.items():
                missing_quality.append({
                    "factor": factor,
                    "missing_or_unavailable_rows": categorical.where(F.col(category_col).isNull()).count(),
                    "nonmissing_mapped_rows": categorical.where(F.col(category_col).isNotNull()).count(),
                })
            event_ids_2023 = (categorical.where((F.col("source_year") == 2023) & F.col("source_event_id").isNotNull() & (F.col("source_event_id") != ""))
                              .groupBy("region", "source_event_id").count().where(F.col("count") > 1))
            event_id_summary = [row.asDict() for row in event_ids_2023.groupBy("region").agg(
                F.count("*").alias("duplicate_id_groups"), F.sum(F.col("count") - 1).alias("duplicate_id_excess_rows")).orderBy("region").collect()]

            category_frames = []
            for factor in FACTOR_ORDER:
                for year_key, header in mapping["factors"][factor]["source_columns_by_year"].items():
                    if header is None:
                        continue
                    category_frames.append(selected.where(F.col("source_year") == int(year_key)).select(
                        "source_year", "region", F.lit(factor).alias("factor"),
                        F.lit(header).alias("source_column"), F.col("_raw").getItem(header).alias("raw_value")))
            long_categories = category_frames[0]
            for frame in category_frames[1:]:
                long_categories = long_categories.unionByName(frame)
            category_profiles = [row.asDict() for row in long_categories.groupBy(
                "source_year", "region", "factor", "source_column", "raw_value").count().orderBy(
                    "source_year", "region", "factor", F.desc("count"), "raw_value").collect()]

            # Table I counts individuals; separately report row-level severity labels.
            target_by_region = {"BANGKOK": "Bangkok", "CHONBURI": "Chonburi", "NAKHON_RATCHASIMA": "Nakhon Ratchasima"}
            person_by_region = {row["region"]: row.asDict() for row in person_aggregates}
            table_i_rows = []
            for region, target in target_by_region.items():
                local = person_by_region.get(region, {})
                for metric, key in (("FATAL", "local_fatalities_people"), ("MAJOR", "local_serious_injuries_people"), ("MINOR", "local_minor_injuries_people")):
                    local_value = local.get(key)
                    paper_value = PAPER_TOTALS[region][metric]
                    complete_coverage = metric == "FATAL" or int(local.get({"MAJOR":"rows_with_valid_serious_count","MINOR":"rows_with_valid_minor_count"}[metric], 0) or 0) == int(local.get("rows_with_valid_fatality_count", 0) or 0)
                    table_i_rows.append({
                        "province": target,
                        "metric": metric,
                        "paper_table_i_individuals": paper_value,
                        "local_source_person_count": local_value,
                        "local_coverage": "2019-2024 fatalities only; source vintage differs/unknown" if metric == "FATAL" else "2020-2024 only; 2019 subtype field absent",
                        "numeric_difference_local_minus_paper": (local_value - paper_value) if local_value is not None else None,
                        "comparison_status": "DESCRIPTIVE_NOT_REPRODUCTION: source snapshot and 2019 subtype coverage differ" if complete_coverage else "PARTIAL_COVERAGE_NOT_COMPARABLE",
                    })
                total_local = sum(int(local.get(key, 0) or 0) for key in ("local_fatalities_people", "local_serious_injuries_people", "local_minor_injuries_people"))
                table_i_rows.append({
                    "province": target, "metric": "TOTAL", "paper_table_i_individuals": PAPER_TOTALS[region]["TOTAL"],
                    "local_source_person_count": total_local,
                    "local_coverage": "fatalities 2019-2024 plus injury subtypes 2020-2024; incomplete",
                    "numeric_difference_local_minus_paper": total_local - PAPER_TOTALS[region]["TOTAL"],
                    "comparison_status": "INCOMPLETE_2019_INJURY_SUBTYPES_AND_SOURCE_VINTAGE",
                })

            event_severity_counts = {region: {"FATAL": 0, "MAJOR": 0, "MINOR": 0} for region in target_by_region}
            for row in severity_rows:
                if row["severity_label"]:
                    event_severity_counts[row["region"]][row["severity_label"]] += row["count"]

            # Build one row per classifiable source record; no source-ID deduplication.
            category_records = categorical.select(
                "source_id", "source_row_id", "source_event_id", "source_year", "source_filename", "source_record_number",
                "region", "province_source", "severity_label", "severity_status", "mixed_fatal_outcomes", "mixed_injury_outcomes",
                "parsed_occurrence_date", "time_period", "time_parse_status", "month_parse_status",
                *[factor_raw_columns[factor] for factor in FACTOR_ORDER],
                *[factor_category_columns[factor] for factor in FACTOR_ORDER],
                "missing_factors_json", "transaction_eligible")
            category_records.write.mode("errorifexists").parquet(str(stage / "categorical_records"))

            provincial_count = selected_count
            unselected_count = base.count() - provincial_count
            classifiable_count = sum(sum(value.values()) for value in event_severity_counts.values())
            category_counts = {factor: sum(1 for row in vocabulary_rows if row["factor"] == factor) for factor in FACTOR_ORDER}
            java_pid = getattr(getattr(spark.sparkContext, "_gateway", None), "proc", None)
            java_pid = getattr(java_pid, "pid", None)
            java_rss_mib = _proc_rss_mib(java_pid)
            spark.stop()
        except Exception:
            spark.stop()
            raise

        try:
            verify_manifest_sources(source_manifest)
            inventory_after = inventory_sources(Path(source_manifest["sources"][0]["relative_path"]).parent)
        except ManifestError as exc:
            raise PreprocessingError(f"Raw source verification after preprocessing failed: {exc}") from exc
        if inventory_after["source_id"] != source_manifest["source_id"]:
            raise PreprocessingError("Raw source inventory changed during preprocessing")

        # Persist compact review tables and evidence only after Spark validation.
        result_root = stage / "results"
        _write_csv(result_root / "province_year_counts.csv", ["source_year", "region", "count"], prov_counts)
        _write_csv(result_root / "all_province_label_counts.csv", ["source_year", "province_source", "count"], all_province_counts)
        _write_csv(result_root / "severity_event_counts.csv", ["region", "source_year", "severity_label", "severity_status", "count"], severity_rows)
        _write_csv(result_root / "table_i_person_count_comparison.csv", ["province", "metric", "paper_table_i_individuals", "local_source_person_count", "local_coverage", "numeric_difference_local_minus_paper", "comparison_status"], table_i_rows)
        _write_csv(result_root / "category_profiles.csv", ["source_year", "region", "factor", "source_column", "raw_value", "count"], category_profiles)
        _write_csv(result_root / "factor_quality.csv", ["factor", "missing_or_unavailable_rows", "nonmissing_mapped_rows"], missing_quality)
        _write_csv(result_root / "temporal_parse_quality.csv", ["source_year", "time_parse_status", "month_parse_status", "count"], time_quality)
        _write_csv(result_root / "class_balance.csv", ["region", "severity_label", "count"], class_balance)
        _write_csv(result_root / "event_id_duplicates_2023_by_region.csv", ["region", "duplicate_id_groups", "duplicate_id_excess_rows"], event_id_summary)

        summary = {
            "step_id": "BDA-STEP-11",
            "master_guide_steps": ["S17", "S18", "S19", "S20", "S21", "S22", "S23", "S24", "S25"],
            "artifact_id": artifact_id,
            "source_id": source_manifest["source_id"],
            "canonical_artifact": str(canonical_path),
            "schema_id": schema["schema_id"],
            "mapping_id": mapping["mapping_id"],
            "claim_level": "independent_reconstruction",
            "population_unit": "source_record; repeated event ID ambiguity is retained and no rows are deduplicated",
            "paper_exact_reproduction_claim": False,
            "source_rows": 149906,
            "selected_three_province_source_records": provincial_count,
            "outside_three_exact_province_labels_or_missing_province": unselected_count,
            "classifiable_selected_source_records": classifiable_count,
            "transaction_eligible_source_records": transaction_count,
            "unclassified_selected_records": provincial_count - classifiable_count,
            "paper_table_i_total_individuals": 24037,
            "local_selected_records_vs_paper_individuals": {
                "local_source_records": provincial_count,
                "paper_table_i_individuals": 24037,
                "comparison_status": "NOT_COMPARABLE_DIFFERENT_UNITS",
            },
            "actual_predictor_category_dimensions": len(vocab_tokens),
            "reported_paper_encoded_dimension_target": 132,
            "severity_excluded_from_one_hot_X": True,
            "severity_in_item_arrays_once": True,
            "one_hot_binary_validated": True,
            "item_array_one_hot_population_parity": True,
            "event_identity_status": "UNRESOLVED: 2023 ACC_CODE repeats across distinct raw rows; source_row_id remains row provenance only",
            "mapping_limitations": [
                "Author location (63-to-25) and collision (92-to-30) grouping maps are unavailable; exact raw categories use labeled identity tokens.",
                "2019 road classification and first-vehicle mappings are unavailable/semantically unresolved.",
                "2019 serious/minor outcome fields are absent; selected rows remain in categorical output with null severity and are not transaction-eligible.",
                "MOT source records and the paper's Table I individuals are different units and likely different snapshots.",
                "No SMOTE-Tomek, Apriori, CAR, pruning, or final association-rule experiment was run."
            ],
            "validation_status": "PREPROCESSING_VALIDATED; PAPER_METHOD_EQUIVALENCE_BLOCKED",
            "resource_observation": {
                "wsl_mem_available_gib_before": mem_start,
                "wsl_mem_available_gib_after_spark": _mem_available_gib(),
                "python_process_max_rss_mib": _rss_max_mib(),
                "spark_java_process_rss_mib_at_end": java_rss_mib,
                "elapsed_seconds": round(time.monotonic() - started, 3),
                "spark_master": "local[2]",
                "spark_driver_memory": "2g",
                "shuffle_partitions": 4,
                "spark_cache_used": False,
            },
        }
        _write_json(result_root / "preprocessing_summary.json", summary)
        _write_json(result_root / "vocabulary.json", {
            "vocabulary_version": 1, "mapping_id": mapping["mapping_id"],
            "claim_level": mapping["claim_level"], "feature_count": len(vocab_tokens),
            "features": vocabulary_rows, "severity_tokens": ["SEVERITY_FATAL", "SEVERITY_MAJOR", "SEVERITY_MINOR"],
            "severity_in_X": False,
        })

        # Descriptive SVG: counts are source-record counts, not published people counts.
        _write_province_svg(stage / "visualizations" / "province_source_records.svg", prov_counts)
        _write_severity_svg(stage / "visualizations" / "classifiable_event_severity_counts.svg", class_balance)

        for name in ("provincial_records", "categorical_records", "items", "onehot"):
            candidate = stage / name
            if not candidate.exists():
                raise PreprocessingError(f"Required staged output is missing: {name}")
        # Ensure every versioned destination remains new and separate.
        destinations = {
            "provincial_records": finals["provincial"] / "records",
            "categorical_records": finals["categorical"] / "records",
            "items": finals["transactions"] / "items",
            "onehot": finals["transactions"] / "onehot",
        }
        finals["provincial"].mkdir(parents=True)
        finals["categorical"].mkdir(parents=True)
        finals["transactions"].mkdir(parents=True)
        for source_name, destination in destinations.items():
            os.replace(stage / source_name, destination)
        os.replace(stage / "vocabulary.json", finals["transactions"] / "vocabulary.json")
        result_files = _output_files(result_root)
        visual_files = _output_files(stage / "visualizations")
        for src, final_root in ((result_root, finals["results"]), (stage / "visualizations", finals["visualizations"])):
            final_root.parent.mkdir(parents=True, exist_ok=True)
            os.replace(src, final_root)
        output_manifest = {
            "manifest_version": 1,
            "artifact_id": artifact_id,
            "source_id": source_manifest["source_id"],
            "source_fingerprints": [
                {"year": item["year"], "filename": item["filename"], "size_bytes": item["size_bytes"], "sha256": item["sha256"]}
                for item in source_manifest["sources"]
            ],
            "source_manifest_path": str(manifest_path),
            "canonical_input_artifact": str(canonical_path),
            "canonical_schema_id": schema["schema_id"],
            "schema_config_sha256": schema_sha,
            "mapping_id": mapping["mapping_id"],
            "mapping_config_sha256": mapping_sha,
            "implementation_sha256": implementation_sha,
            "claim_level": "independent_reconstruction",
            "row_counts": {
                "canonical_source": 149906,
                "selected_province_records": provincial_count,
                "classifiable_selected_records": classifiable_count,
                "transaction_eligible_records": transaction_count,
                "onehot_records": transaction_count,
                "item_array_records": transaction_count,
            },
            "outputs": {key: value.as_posix() for key, value in finals.items()},
            "result_files": result_files,
            "visualization_files": visual_files,
            "data_files": {
                key: _output_files(finals[key]) for key in ("provincial", "categorical", "transactions")
            },
            "validation_status": summary["validation_status"],
            "paper_experiment_ready": False,
            "blockers": summary["mapping_limitations"],
        }
        _write_json(finals["manifest"], output_manifest)
        shutil.rmtree(stage, ignore_errors=True)
        return finals
    except Exception:
        shutil.rmtree(stage, ignore_errors=True)
        raise


def _write_province_svg(path: Path, rows: list[dict[str, Any]]) -> None:
    """Write a small static SVG without a plotting dependency."""
    grouped: dict[int, dict[str, int]] = {}
    for row in rows:
        grouped.setdefault(int(row["source_year"]), {})[row["region"]] = int(row["count"])
    width, height = 900, 500
    left, top, plot_w, plot_h = 85, 45, 760, 340
    max_value = max((value for year in grouped.values() for value in year.values()), default=1)
    colors = {"BANGKOK": "#2457a7", "CHONBURI": "#e17c24", "NAKHON_RATCHASIMA": "#3a8b57"}
    labels = {"BANGKOK": "Bangkok", "CHONBURI": "Chonburi", "NAKHON_RATCHASIMA": "Nakhon Ratchasima"}
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             '<rect width="100%" height="100%" fill="white"/>',
             '<text x="450" y="25" text-anchor="middle" font-family="sans-serif" font-size="18">Selected-province source-record counts by file year</text>',
             '<text x="450" y="480" text-anchor="middle" font-family="sans-serif" font-size="12">File year (source records; not Table I individual counts)</text>',
             f'<line x1="{left}" y1="{top+plot_h}" x2="{left+plot_w}" y2="{top+plot_h}" stroke="#333"/>',
             f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="#333"/>']
    years = sorted(grouped)
    positions = {year: left + 30 + i * ((plot_w - 60) / max(1, len(years)-1)) for i, year in enumerate(years)}
    for tick in range(0, 5):
        value = max_value * tick / 4
        y = top + plot_h - plot_h * tick / 4
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left+plot_w}" y2="{y:.1f}" stroke="#ddd"/>')
        parts.append(f'<text x="{left-8}" y="{y+4:.1f}" text-anchor="end" font-family="sans-serif" font-size="10">{int(value)}</text>')
    for region, color in colors.items():
        points = []
        for year in years:
            val = grouped[year].get(region, 0)
            x = positions[year]
            y = top + plot_h - plot_h * val / max_value
            points.append(f"{x:.1f},{y:.1f}")
            parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{color}"/>')
            parts.append(f'<text x="{x:.1f}" y="{top+plot_h+18}" text-anchor="middle" font-family="sans-serif" font-size="11">{year}</text>')
        parts.append(f'<polyline points="{" ".join(points)}" fill="none" stroke="{color}" stroke-width="2"/>')
    for i, (region, color) in enumerate(colors.items()):
        x = 100 + i * 235
        parts.append(f'<line x1="{x}" y1="430" x2="{x+24}" y2="430" stroke="{color}" stroke-width="3"/>')
        parts.append(f'<text x="{x+30}" y="434" font-family="sans-serif" font-size="12">{labels[region]}</text>')
    parts.append('<text x="450" y="458" text-anchor="middle" font-family="sans-serif" font-size="10">Paper Table I reports individuals; local source-row counts are descriptive and not directly comparable.</text>')
    parts.append("</svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def _write_severity_svg(path: Path, rows: list[dict[str, Any]]) -> None:
    """Plot classifiable source-record labels; it is not the Table I people chart."""
    regions = ["BANGKOK", "CHONBURI", "NAKHON_RATCHASIMA"]
    labels = {"BANGKOK": "Bangkok", "CHONBURI": "Chonburi", "NAKHON_RATCHASIMA": "Nakhon Ratchasima"}
    classes = ["FATAL", "MAJOR", "MINOR"]
    colors = {"FATAL": "#b43b3b", "MAJOR": "#e39a2c", "MINOR": "#3a8b57"}
    counts = {region: {severity: 0 for severity in classes} for region in regions}
    for row in rows:
        counts[row["region"]][row["severity_label"]] = int(row["count"])
    width, height = 900, 480
    left, top, plot_w, plot_h = 85, 50, 760, 320
    max_value = max((value for region in regions for value in counts[region].values()), default=1)
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
             '<rect width="100%" height="100%" fill="white"/>',
             '<text x="450" y="25" text-anchor="middle" font-family="sans-serif" font-size="18">Event-level severity labels in classifiable source records</text>',
             '<text x="450" y="457" text-anchor="middle" font-family="sans-serif" font-size="11">2020–2024 only; independent priority labels, not Table I individuals</text>',
             f'<line x1="{left}" y1="{top+plot_h}" x2="{left+plot_w}" y2="{top+plot_h}" stroke="#333"/>',
             f'<line x1="{left}" y1="{top}" x2="{left}" y2="{top+plot_h}" stroke="#333"/>']
    for tick in range(5):
        value = max_value * tick / 4
        y = top + plot_h - plot_h * tick / 4
        parts.append(f'<line x1="{left}" y1="{y:.1f}" x2="{left+plot_w}" y2="{y:.1f}" stroke="#ddd"/>')
        parts.append(f'<text x="{left-8}" y="{y+4:.1f}" text-anchor="end" font-family="sans-serif" font-size="10">{int(value)}</text>')
    group_width = plot_w / len(regions)
    bar_width = 42
    for region_index, region in enumerate(regions):
        center = left + group_width * (region_index + 0.5)
        for class_index, severity in enumerate(classes):
            value = counts[region][severity]
            x = center + (class_index - 1) * (bar_width + 8) - bar_width / 2
            bar_height = plot_h * value / max_value
            y = top + plot_h - bar_height
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_width}" height="{bar_height:.1f}" fill="{colors[severity]}"/>')
            parts.append(f'<text x="{x+bar_width/2:.1f}" y="{y-4:.1f}" text-anchor="middle" font-family="sans-serif" font-size="9">{value}</text>')
        parts.append(f'<text x="{center:.1f}" y="{top+plot_h+20}" text-anchor="middle" font-family="sans-serif" font-size="11">{labels[region]}</text>')
    for i, severity in enumerate(classes):
        x = 250 + i * 145
        parts.append(f'<rect x="{x}" y="410" width="12" height="12" fill="{colors[severity]}"/>')
        parts.append(f'<text x="{x+18}" y="421" font-family="sans-serif" font-size="11">{severity}</text>')
    parts.append("</svg>")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(parts) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("artifacts/manifests/raw_sources.json"))
    parser.add_argument("--schema", type=Path, default=Path("configs/data_schema.yaml"))
    parser.add_argument("--mapping", type=Path, default=Path("configs/category_mappings.yaml"))
    args = parser.parse_args(argv)
    try:
        outputs = create_preprocessing_artifacts(args.manifest, args.schema, args.mapping)
    except (PreprocessingError, ManifestError, OSError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    for key, value in outputs.items():
        print(f"{key}={value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
