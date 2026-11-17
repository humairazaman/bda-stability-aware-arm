"""Lossless, source-fingerprinted canonical ingestion for annual TRAMS CSVs."""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
from pathlib import Path
from typing import Any

from bda_arm.shared.artifacts import (
    EXPECTED_YEARS,
    ManifestError,
    inventory_sources,
    load_manifest,
    verify_manifest_sources,
)

EXPECTED_SOURCE_ID = "c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45"
CANONICAL_SCHEMA_VERSION = 1
CANONICAL_PARSER_ID = "stdlib-csv-strict-utf8-sig-comma-v1"
HASH_CHUNK_SIZE = 1024 * 1024
_SAFE_FIELD = re.compile(r"^[a-z][a-z0-9_]*$")


class IngestionError(RuntimeError):
    """Raised when a source, schema, or canonical artifact fails validation."""


def sha256_file(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while chunk := stream.read(HASH_CHUNK_SIZE):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def stable_source_row_id(source_id: str, year: int, record_number: int) -> str:
    """Return a stable ID for one source logical record, not for an accident."""
    if not source_id or year not in EXPECTED_YEARS or record_number < 1:
        raise IngestionError("source_id, expected year, and positive record_number are required")
    payload = f"{source_id}\0{year}\0{record_number}".encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def iter_csv_records(path: Path | str, encoding: str = "utf-8-sig", delimiter: str = ","):
    """Yield source header and each logical record without replacement or skips."""
    source = Path(path)
    try:
        with source.open("r", encoding=encoding, errors="strict", newline="") as stream:
            reader = csv.reader(stream, delimiter=delimiter, strict=True)
            try:
                headers = next(reader)
            except StopIteration as exc:
                raise IngestionError(f"CSV has no header record: {source}") from exc
            if not headers or any(name == "" for name in headers):
                raise IngestionError(f"CSV has empty header names: {source}")
            if len(headers) != len(set(headers)):
                raise IngestionError(f"CSV has duplicate header names: {source}")
            for record_number, values in enumerate(reader, start=1):
                yield headers, record_number, values
    except (UnicodeDecodeError, csv.Error) as exc:
        raise IngestionError(f"Strict CSV decoding/parsing failed for {source}: {exc}") from exc


def load_schema_config(path: Path | str) -> tuple[dict[str, Any], bytes]:
    """Load the JSON-compatible YAML schema using only the standard library."""
    config_path = Path(path)
    try:
        config_bytes = config_path.read_bytes()
        config = json.loads(config_bytes.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise IngestionError(f"Cannot read JSON-compatible YAML schema {config_path}: {exc}") from exc
    validate_schema_config(config)
    return config, config_bytes


def validate_schema_config(config: Any) -> None:
    if not isinstance(config, dict):
        raise IngestionError("Schema configuration root must be an object")
    if config.get("schema_version") != CANONICAL_SCHEMA_VERSION:
        raise IngestionError("Unsupported canonical schema_version")
    if config.get("expected_years") != list(EXPECTED_YEARS):
        raise IngestionError("Schema expected_years must be exactly 2019–2024")
    if not isinstance(config.get("source_id"), str) or not config["source_id"]:
        raise IngestionError("Schema source_id is required")
    generated = config.get("generated_fields")
    fields = config.get("fields")
    if not isinstance(generated, dict) or not isinstance(fields, dict) or not fields:
        raise IngestionError("Schema must define generated_fields and fields mappings")
    all_names = list(generated) + list(fields)
    if len(all_names) != len(set(all_names)):
        raise IngestionError("Generated and mapped canonical field names must be unique")
    if "raw_fields_json" not in generated:
        raise IngestionError("Schema must include raw_fields_json to preserve original fields")
    for name, definition in generated.items():
        if not _SAFE_FIELD.fullmatch(name) or not isinstance(definition, dict):
            raise IngestionError(f"Invalid generated canonical field definition: {name}")
        if definition.get("type") not in ("string", "integer", "long"):
            raise IngestionError(f"Unsupported generated field type for {name}")
    expected_year_keys = {str(year) for year in EXPECTED_YEARS}
    for name, definition in fields.items():
        if not _SAFE_FIELD.fullmatch(name) or not isinstance(definition, dict):
            raise IngestionError(f"Invalid canonical field definition: {name}")
        if definition.get("type") != "string":
            raise IngestionError(f"Source-preserving fields must remain strings: {name}")
        source_columns = definition.get("source_columns_by_year")
        enabled = definition.get("production_mapping_allowed_by_year")
        if not isinstance(source_columns, dict) or set(source_columns) != expected_year_keys:
            raise IngestionError(f"{name} must define source_columns_by_year for every year")
        if not isinstance(enabled, dict) or set(enabled) != expected_year_keys:
            raise IngestionError(f"{name} must define production_mapping_allowed_by_year for every year")
        for year_key in expected_year_keys:
            source_column = source_columns[year_key]
            allowed = enabled[year_key]
            if not isinstance(allowed, bool):
                raise IngestionError(f"{name} mapping permission for {year_key} must be boolean")
            if source_column is not None and not isinstance(source_column, (str, list)):
                raise IngestionError(f"Invalid source column mapping for {name}/{year_key}")
            if allowed and not isinstance(source_column, str):
                raise IngestionError(f"Enabled mapping {name}/{year_key} requires exactly one source column")
            if isinstance(source_column, list) and not all(isinstance(item, str) for item in source_column):
                raise IngestionError(f"Candidate source columns for {name}/{year_key} must be strings")


def validate_schema_against_profiles(config: dict[str, Any], manifest: dict[str, Any],
                                     profiles: dict[str, dict[str, Any]]) -> None:
    if config["source_id"] != manifest["source_id"]:
        raise IngestionError("Schema source_id does not match the verified source manifest")
    if set(profiles) != {str(year) for year in EXPECTED_YEARS}:
        raise IngestionError("S15 profiles must cover exactly 2019–2024")
    for year in EXPECTED_YEARS:
        profile = profiles[str(year)]
        columns = profile.get("columns")
        if not isinstance(columns, list) or len(columns) != profile.get("column_count"):
            raise IngestionError(f"Invalid S15 column profile for {year}")
        if profile.get("encoding") != "utf-8-sig" or profile.get("delimiter") != ",":
            raise IngestionError(f"Unexpected or unverified parser settings for {year}")
        if profile.get("malformed_record_count") != 0:
            raise IngestionError(f"S15 recorded malformed-width rows for {year}; review before canonicalization")
        for name, definition in config["fields"].items():
            source_column = definition["source_columns_by_year"][str(year)]
            enabled = definition["production_mapping_allowed_by_year"][str(year)]
            candidates = source_column if isinstance(source_column, list) else ([source_column] if source_column else [])
            missing = [candidate for candidate in candidates if candidate not in columns]
            if missing:
                raise IngestionError(f"Configured source column(s) missing for {name}/{year}: {missing}")
            if enabled and source_column not in columns:
                raise IngestionError(f"Enabled production mapping missing from observed schema: {name}/{year}")


def canonicalize_record(source_id: str, year: int, filename: str, record_number: int,
                        headers: list[str], values: list[str], config: dict[str, Any]) -> dict[str, Any]:
    """Add provenance and evidence-approved aliases without altering source strings."""
    if len(headers) != len(values):
        raise IngestionError(f"Unequal field count at {filename} record {record_number}")
    if len(headers) != len(set(headers)):
        raise IngestionError(f"Duplicate headers cannot safely map fields in {filename}")
    raw_fields = dict(zip(headers, values, strict=True))
    result: dict[str, Any] = {
        "source_id": source_id,
        "source_year": year,
        "source_filename": filename,
        "source_record_number": record_number,
        "source_row_id": stable_source_row_id(source_id, year, record_number),
    }
    if "row_quality_flags_json" in config["generated_fields"]:
        flags = []
        if all(value == "" for value in values):
            flags.append("all_fields_empty")
        elif all(value.strip() == "" for value in values):
            flags.append("all_fields_empty_or_whitespace")
        result["row_quality_flags_json"] = json.dumps(flags, separators=(",", ":"))
    for name, definition in config["fields"].items():
        source_column = definition["source_columns_by_year"][str(year)]
        allowed = definition["production_mapping_allowed_by_year"][str(year)]
        result[name] = raw_fields[source_column] if allowed and source_column is not None else None
    result["raw_fields_json"] = json.dumps(raw_fields, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    return result


class EventIdentityAudit:
    """Disk-backed duplicate audit; it never removes or rewrites records."""

    def __init__(self, database_path: Path | str, config: dict[str, Any]):
        self.connection = sqlite3.connect(str(database_path))
        self.config = config
        self.connection.execute(
            "CREATE TABLE records (source_year INTEGER NOT NULL, record_number INTEGER NOT NULL, event_id TEXT, raw_hash TEXT NOT NULL, feature_hash TEXT NOT NULL, all_empty INTEGER NOT NULL)"
        )
        self.connection.execute("CREATE INDEX records_event_idx ON records(event_id, source_year)")
        self.connection.execute("CREATE INDEX records_raw_idx ON records(raw_hash, source_year)")
        self.connection.execute("CREATE INDEX records_feature_idx ON records(feature_hash, source_year)")

    def add(self, year: int, record_number: int, headers: list[str], values: list[str]) -> None:
        raw = dict(zip(headers, values, strict=True))
        event_column = self.config["fields"]["source_event_id"]["source_columns_by_year"][str(year)]
        event_id = raw.get(event_column) if event_column else None
        raw_json = json.dumps(raw, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        feature_values = {key: value for key, value in raw.items() if key != event_column}
        feature_json = json.dumps(feature_values, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
        raw_hash = hashlib.sha256(raw_json.encode("utf-8")).hexdigest()
        feature_hash = hashlib.sha256(feature_json.encode("utf-8")).hexdigest()
        self.connection.execute(
            "INSERT INTO records(source_year, record_number, event_id, raw_hash, feature_hash, all_empty) VALUES (?, ?, ?, ?, ?, ?)",
            (year, record_number, event_id, raw_hash, feature_hash, int(all(value == "" for value in values))),
        )

    def close(self) -> None:
        self.connection.commit()
        self.connection.close()

    def summary(self, profiles: dict[str, dict[str, Any]]) -> dict[str, Any]:
        conn = self.connection
        by_year: dict[str, Any] = {}
        for year in EXPECTED_YEARS:
            key = str(year)
            id_column = self.config["fields"]["source_event_id"]["source_columns_by_year"][key]
            total = conn.execute("SELECT COUNT(*) FROM records WHERE source_year=?", (year,)).fetchone()[0]
            if id_column is None:
                by_year[key] = {
                    "source_id_column": None,
                    "source_id_column_present": False,
                    "rows_audited": total,
                    "ids_available": 0,
                    "ids_missing_or_unavailable": total,
                    "blank_ids": None,
                    "whitespace_only_ids": None,
                    "distinct_nonempty_ids": 0,
                    "duplicate_id_groups": 0,
                    "duplicate_id_excess_rows": 0,
                    "duplicate_id_groups_with_identical_raw_rows": 0,
                    "duplicate_id_groups_with_different_raw_rows": 0,
                }
                continue
            blank = conn.execute(
                "SELECT COUNT(*) FROM records WHERE source_year=? AND (event_id IS NULL OR event_id='')", (year,)
            ).fetchone()[0]
            whitespace = conn.execute(
                "SELECT COUNT(*) FROM records WHERE source_year=? AND event_id IS NOT NULL AND event_id<>'' AND trim(event_id)=''", (year,)
            ).fetchone()[0]
            distinct = conn.execute(
                "SELECT COUNT(DISTINCT event_id) FROM records WHERE source_year=? AND event_id IS NOT NULL AND event_id<>''", (year,)
            ).fetchone()[0]
            duplicate_groups = conn.execute(
                "SELECT COUNT(*) FROM (SELECT event_id FROM records WHERE source_year=? AND event_id IS NOT NULL AND event_id<>'' GROUP BY event_id HAVING COUNT(*)>1)",
                (year,),
            ).fetchone()[0]
            excess_rows = conn.execute(
                "SELECT COALESCE(SUM(n-1),0) FROM (SELECT COUNT(*) AS n FROM records WHERE source_year=? AND event_id IS NOT NULL AND event_id<>'' GROUP BY event_id HAVING COUNT(*)>1)",
                (year,),
            ).fetchone()[0]
            duplicate_shapes = conn.execute(
                "SELECT COUNT(*), COALESCE(SUM(CASE WHEN raw_shapes=1 THEN 1 ELSE 0 END),0), COALESCE(SUM(CASE WHEN raw_shapes>1 THEN 1 ELSE 0 END),0) "
                "FROM (SELECT event_id, COUNT(DISTINCT raw_hash) AS raw_shapes FROM records WHERE source_year=? AND event_id IS NOT NULL AND event_id<>'' GROUP BY event_id HAVING COUNT(*)>1)",
                (year,),
            ).fetchone()
            by_year[key] = {
                "source_id_column": id_column,
                "source_id_column_present": True,
                "rows_audited": total,
                "ids_available": total - blank,
                "ids_missing_or_unavailable": blank,
                "blank_ids": blank,
                "whitespace_only_ids": whitespace,
                "distinct_nonempty_ids": distinct,
                "duplicate_id_groups": duplicate_groups,
                "duplicate_id_excess_rows": excess_rows,
                "duplicate_id_groups_with_identical_raw_rows": duplicate_shapes[1],
                "duplicate_id_groups_with_different_raw_rows": duplicate_shapes[2],
            }

        cross_year = conn.execute(
            "SELECT COUNT(*) FROM (SELECT event_id FROM records WHERE event_id IS NOT NULL AND event_id<>'' GROUP BY event_id HAVING COUNT(DISTINCT source_year)>1)"
        ).fetchone()[0]
        cross_year_examples = [
            {"event_id": event_id, "years": [int(year) for year in years.split(",")], "record_count": int(count)}
            for event_id, years, count in conn.execute(
                "SELECT event_id, GROUP_CONCAT(DISTINCT source_year), COUNT(*) FROM records "
                "WHERE event_id IS NOT NULL AND event_id<>'' GROUP BY event_id HAVING COUNT(DISTINCT source_year)>1 "
                "ORDER BY event_id LIMIT 20"
            ).fetchall()
        ]
        same_year_duplicate_id_examples = {
            str(year): [
                {"event_id": event_id, "source_record_numbers": [int(item) for item in record_numbers.split(",")],
                 "record_count": int(count), "distinct_raw_rows": int(raw_variants)}
                for event_id, record_numbers, count, raw_variants in conn.execute(
                    "SELECT event_id, GROUP_CONCAT(record_number), COUNT(*), COUNT(DISTINCT raw_hash) "
                    "FROM records WHERE source_year=? AND event_id IS NOT NULL AND event_id<>'' "
                    "GROUP BY event_id HAVING COUNT(*)>1 ORDER BY event_id LIMIT 20", (year,)
                ).fetchall()
            ]
            for year in EXPECTED_YEARS
        }
        repeated_raw_groups = conn.execute(
            "SELECT COUNT(*) FROM (SELECT raw_hash FROM records GROUP BY raw_hash HAVING COUNT(*)>1)"
        ).fetchone()[0]
        repeated_raw_excess_rows = conn.execute(
            "SELECT COALESCE(SUM(n-1),0) FROM (SELECT COUNT(*) AS n FROM records GROUP BY raw_hash HAVING COUNT(*)>1)"
        ).fetchone()[0]
        repeated_feature_groups = conn.execute(
            "SELECT COUNT(*) FROM (SELECT source_year, feature_hash FROM records GROUP BY source_year, feature_hash HAVING COUNT(*)>1)"
        ).fetchone()[0]
        repeated_feature_groups_without_ids = conn.execute(
            "SELECT COUNT(*) FROM (SELECT source_year, feature_hash FROM records GROUP BY source_year, feature_hash "
            "HAVING COUNT(*)>1 AND SUM(CASE WHEN event_id IS NULL OR event_id='' THEN 1 ELSE 0 END)>0)"
        ).fetchone()[0]
        repeated_feature_rows_without_ids = conn.execute(
            "SELECT COALESCE(SUM(rows_without_id),0) FROM (SELECT SUM(CASE WHEN event_id IS NULL OR event_id='' THEN 1 ELSE 0 END) AS rows_without_id "
            "FROM records GROUP BY source_year, feature_hash HAVING COUNT(*)>1)"
        ).fetchone()[0]
        identical_raw_examples = [
            {"source_year": int(year), "source_record_numbers": [int(item) for item in record_numbers.split(",")],
             "record_count": int(count), "raw_signature": signature}
            for year, record_numbers, count, signature in conn.execute(
                "SELECT MIN(source_year), GROUP_CONCAT(record_number), COUNT(*), raw_hash FROM records GROUP BY raw_hash HAVING COUNT(*)>1 "
                "ORDER BY COUNT(*) DESC, raw_hash LIMIT 20"
            ).fetchall()
        ]
        all_empty_by_year = {
            str(year): conn.execute("SELECT COUNT(*) FROM records WHERE source_year=? AND all_empty=1", (year,)).fetchone()[0]
            for year in EXPECTED_YEARS
        }
        return {
            "identity_policy": "ACC_CODE is treated as a source identifier candidate only where the observed field exists; source_row_id is provenance identity. No record is deduplicated.",
            "yearly": by_year,
            "cross_year_duplicate_id_groups": cross_year,
            "cross_year_duplicate_id_examples_limit_20": cross_year_examples,
            "same_year_duplicate_id_examples_limit_20": same_year_duplicate_id_examples,
            "exact_raw_record_duplicate_groups": repeated_raw_groups,
            "exact_raw_record_duplicate_excess_rows": repeated_raw_excess_rows,
            "same_year_feature_signature_duplicate_groups_without_source_id": repeated_feature_groups_without_ids,
            "same_year_feature_signature_rows_without_source_id_in_duplicate_groups": repeated_feature_rows_without_ids,
            "same_year_feature_signature_duplicate_groups_all": repeated_feature_groups,
            "all_empty_rows_by_year": all_empty_by_year,
            "all_empty_rows_total": sum(all_empty_by_year.values()),
            "exact_raw_record_examples_limit_20": identical_raw_examples,
            "signature_definition": "SHA-256 of ordered original header/value JSON; feature signature excludes the configured ACC_CODE column and is compared within source year. Hash matches are diagnostic candidates, not proof that two rows are the same accident.",
        }


def _spark_schema(config: dict[str, Any]):
    try:
        from pyspark.sql.types import IntegerType, LongType, StringType, StructField, StructType
    except ImportError as exc:
        raise IngestionError("Existing PySpark is unavailable; no package was installed") from exc
    types = {"string": StringType, "integer": IntegerType, "long": LongType}
    fields = []
    for name, definition in config["generated_fields"].items():
        fields.append(StructField(name, types[definition["type"]](), True))
    for name, definition in config["fields"].items():
        fields.append(StructField(name, StringType(), True))
    return StructType(fields)


def _output_files(root: Path) -> list[dict[str, Any]]:
    result = []
    for path in sorted(item for item in root.rglob("*") if item.is_file() and item.name != "artifact_manifest.json"):
        if path.name.startswith(".") or path.suffix == ".crc":
            continue
        digest, size = sha256_file(path)
        result.append({"path": path.relative_to(root).as_posix(), "size_bytes": size, "sha256": digest})
    return result


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2, allow_nan=False) + "\n", encoding="utf-8")


def create_canonical_artifact(manifest_path: Path | str, schema_path: Path | str,
                              profile_summary_path: Path | str,
                              output_root: Path | str = "data/canonical") -> Path:
    """Stream source records to Parquet, with row/ID audits and immutable manifest."""
    try:
        manifest = load_manifest(manifest_path)
        if manifest["source_id"] != EXPECTED_SOURCE_ID:
            raise IngestionError(f"Source ID differs from the approved S16 input: {manifest['source_id']}")
        inventory = inventory_sources(Path(manifest["sources"][0]["relative_path"]).parent)
        if inventory["source_id"] != manifest["source_id"]:
            raise IngestionError("Exact raw directory inventory does not match the source manifest")
        verify_manifest_sources(manifest)
    except ManifestError as exc:
        raise IngestionError(f"Source manifest verification failed: {exc}") from exc

    config, config_bytes = load_schema_config(schema_path)
    profile_path = Path(profile_summary_path)
    try:
        profile_summary = json.loads(profile_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise IngestionError(f"Cannot read S15 profile summary {profile_path}: {exc}") from exc
    if profile_summary.get("source_id") != manifest["source_id"] or profile_summary.get("source_count") != 6:
        raise IngestionError("S15 profile summary does not match the verified six-file source manifest")
    if profile_summary.get("overall_status") != "VERIFIED":
        raise IngestionError("S15 profile is not fully verified; canonical release is blocked")
    profiles = {str(item["year"]): item for item in profile_summary.get("profiles", [])}
    try:
        validate_schema_against_profiles(config, manifest, profiles)
    except IngestionError:
        raise

    config_sha256 = hashlib.sha256(config_bytes).hexdigest()
    implementation_sha256, _ = sha256_file(Path(__file__))
    artifact_id = (f"source-{manifest['source_id']}__{config['schema_id']}-"
                   f"{config_sha256[:12]}-{implementation_sha256[:8]}")
    root = Path(output_root)
    root.mkdir(parents=True, exist_ok=True)
    target = root / artifact_id
    if target.exists():
        raise IngestionError(f"Canonical artifact already exists; refusing overwrite: {target}")
    temporary_artifact = Path(tempfile.mkdtemp(prefix=".s16-canonical-", dir=root))
    try:
        with tempfile.TemporaryDirectory(prefix="bda-s16-stream-") as stream_dir_name:
            stream_dir = Path(stream_dir_name)
            year_json_paths = []
            year_stats: dict[str, Any] = {}
            identity_db = stream_dir / "identity.sqlite3"
            auditor = EventIdentityAudit(identity_db, config)
            try:
                for source in manifest["sources"]:
                    year = source["year"]
                    year_key = str(year)
                    profile = profiles[year_key]
                    source_path = Path(source["source_location"])
                    before_hash, before_size = sha256_file(source_path)
                    if before_hash != source["sha256"] or before_size != source["size_bytes"]:
                        raise IngestionError(f"Source changed before parse: {source['filename']}")
                    output_json = stream_dir / f"accident{year}.jsonl"
                    rows_read = 0
                    accepted = 0
                    rejected_width = 0
                    all_empty_rows = 0
                    all_whitespace_rows = 0
                    headers = profile["columns"]
                    with output_json.open("w", encoding="utf-8", newline="\n") as canonical_stream:
                        rejected_path = temporary_artifact / "rejected_records.jsonl"
                        for observed_headers, record_number, values in iter_csv_records(
                                source_path, encoding=profile["encoding"], delimiter=profile["delimiter"]):
                            if observed_headers != headers:
                                raise IngestionError(f"Header differs from verified S15 profile: {source['filename']}")
                            rows_read = record_number
                            if len(values) != len(headers):
                                rejected_width += 1
                                with rejected_path.open("a", encoding="utf-8", newline="\n") as rejected_stream:
                                    rejected_stream.write(json.dumps({
                                        "source_id": manifest["source_id"],
                                        "source_year": year,
                                        "source_filename": source["filename"],
                                        "source_record_number": rows_read,
                                        "source_row_id": stable_source_row_id(manifest["source_id"], year, rows_read),
                                        "reason": "field_count_mismatch",
                                        "expected_fields": len(headers),
                                        "observed_fields": len(values),
                                        "raw_values": values,
                                    }, ensure_ascii=False, separators=(",", ":")) + "\n")
                                continue
                            row = canonicalize_record(manifest["source_id"], year, source["filename"], rows_read,
                                                      headers, values, config)
                            canonical_stream.write(json.dumps(row, ensure_ascii=False, separators=(",", ":"), allow_nan=False) + "\n")
                            auditor.add(year, rows_read, headers, values)
                            if all(value == "" for value in values):
                                all_empty_rows += 1
                            elif all(value.strip() == "" for value in values):
                                all_whitespace_rows += 1
                            accepted += 1
                    if rows_read != profile["parsed_data_record_count"]:
                        raise IngestionError(
                            f"Parsed record count changed for {year}: S15={profile['parsed_data_record_count']}, S16={rows_read}"
                        )
                    after_hash, after_size = sha256_file(source_path)
                    if after_hash != source["sha256"] or after_size != source["size_bytes"]:
                        raise IngestionError(f"Source changed during parse: {source['filename']}")
                    if rows_read != accepted + rejected_width:
                        raise IngestionError(f"Row accounting failed for {year}")
                    if rows_read != accepted + rejected_width:
                        raise IngestionError(f"Accepted/rejected reconciliation failed for {year}")
                    year_json_paths.append(str(output_json))
                    year_stats[year_key] = {
                        "source_filename": source["filename"],
                        "source_sha256": source["sha256"],
                        "rows_read": rows_read,
                        "canonical_rows_written": accepted,
                        "rejected_field_count_rows": rejected_width,
                        "all_empty_rows_retained": all_empty_rows,
                        "all_whitespace_rows_retained": all_whitespace_rows,
                        "source_columns": len(headers),
                    }
                identity_summary = auditor.summary(profiles)
            finally:
                auditor.close()

            input_total = sum(item["rows_read"] for item in year_stats.values())
            accepted_total = sum(item["canonical_rows_written"] for item in year_stats.values())
            rejected_total = sum(item["rejected_field_count_rows"] for item in year_stats.values())
            if input_total != accepted_total + rejected_total:
                raise IngestionError("Overall source-row accounting failed")
            if input_total != profile_summary["total_parsed_data_records"]:
                raise IngestionError("Canonical input rows do not match the S15 verified total")

            quality_report = {
                "quality_report_version": 1,
                "source_id": manifest["source_id"],
                "schema_id": config["schema_id"],
                "schema_version": config["schema_version"],
                "source_rows_read": input_total,
                "canonical_rows_written": accepted_total,
                "rejected_rows": rejected_total,
                "all_empty_rows_retained": sum(item["all_empty_rows_retained"] for item in year_stats.values()),
                "all_whitespace_rows_retained": sum(item["all_whitespace_rows_retained"] for item in year_stats.values()),
                "accounting_passed": input_total == accepted_total + rejected_total,
                "yearly": year_stats,
                "strict_parser": {"parser_id": CANONICAL_PARSER_ID, "encoding": "utf-8-sig", "delimiter": ",", "strict_csv": True},
                "transform_policy": "Source field strings are copied unchanged; date/numeric parsing, trimming, null-token replacement, deduplication, province filtering, category grouping, and severity classification are not performed.",
                "unperformed_semantic_checks": ["occurrence-date validity", "filename-year versus source occurrence-year reconciliation", "numeric count parsing/consistency", "province alias validation"],
                "mapping_coverage": {
                    name: {year: definition["source_columns_by_year"][year] if definition["production_mapping_allowed_by_year"][year] else None
                           for year in (str(item) for item in EXPECTED_YEARS)}
                    for name, definition in config["fields"].items()
                },
            }
            _write_json(temporary_artifact / "quality_report.json", quality_report)
            _write_json(temporary_artifact / "event_identity_audit.json", identity_summary)

            try:
                from pyspark.sql import SparkSession
            except ImportError as exc:
                raise IngestionError("Existing PySpark is unavailable; refusing to install packages") from exc
            spark = None
            try:
                spark = (SparkSession.builder.appName("bda-s16-canonical-ingestion")
                         .master("local[2]")
                         .config("spark.driver.memory", "2g")
                         .config("spark.sql.shuffle.partitions", "4")
                         .config("spark.sql.files.maxPartitionBytes", str(16 * 1024 * 1024))
                         .config("spark.ui.enabled", "false")
                         .getOrCreate())
                spark.sparkContext.setLogLevel("WARN")
                schema = _spark_schema(config)
                frame = spark.read.schema(schema).json(year_json_paths)
                spark_row_count = frame.count()
                spark_year_counts = {
                    str(row["source_year"]): row["count"]
                    for row in frame.groupBy("source_year").count().collect()
                }
                expected_year_counts = {
                    year: stats["canonical_rows_written"] for year, stats in year_stats.items()
                }
                if spark_row_count != accepted_total or spark_year_counts != expected_year_counts:
                    raise IngestionError("Spark JSON ingestion row counts do not match streamed canonical rows")
                parquet_path = temporary_artifact / "canonical_records"
                (frame.repartition(4, "source_year").write.mode("errorifexists").parquet(str(parquet_path)))
                parquet_readback = spark.read.schema(schema).parquet(str(parquet_path))
                readback_rows = parquet_readback.count()
                readback_years = {
                    str(row["source_year"]): row["count"]
                    for row in parquet_readback.groupBy("source_year").count().collect()
                }
                if readback_rows != accepted_total or readback_years != expected_year_counts:
                    raise IngestionError("Parquet read-back counts differ from accepted source rows")
            finally:
                if spark is not None:
                    spark.stop()

        try:
            inventory_after = inventory_sources(Path(manifest["sources"][0]["relative_path"]).parent)
            verify_manifest_sources(manifest)
        except ManifestError as exc:
            raise IngestionError(f"Raw source verification after canonical write failed: {exc}") from exc
        if inventory_after["source_id"] != manifest["source_id"]:
            raise IngestionError("Exact raw source inventory changed during canonicalization")

        output_manifest = {
            "manifest_version": 1,
            "artifact_id": artifact_id,
            "artifact_type": "canonical_source_preserving_records",
            "source_id": manifest["source_id"],
            "source_fingerprints": [
                {"year": item["year"], "filename": item["filename"], "size_bytes": item["size_bytes"], "sha256": item["sha256"]}
                for item in manifest["sources"]
            ],
            "schema_id": config["schema_id"],
            "schema_version": config["schema_version"],
            "schema_config_sha256": config_sha256,
            "implementation_sha256": implementation_sha256,
            "runtime": {
                "python": sys.version.split()[0],
                "pyspark": importlib.metadata.version("pyspark"),
                "java_home": os.environ.get("JAVA_HOME", "UNKNOWN"),
            },
            "source_profile_id": manifest["source_id"],
            "parser_id": CANONICAL_PARSER_ID,
            "row_count": accepted_total,
            "source_row_count": input_total,
            "accepted_row_count": accepted_total,
            "rejected_row_count": rejected_total,
            "row_count_by_year": {year: stats["canonical_rows_written"] for year, stats in year_stats.items()},
            "validation_status": "VERIFIED" if rejected_total == 0 and input_total == accepted_total else "PARTIAL_WITH_REJECTIONS",
            "validation_checks": {
                "exact_six_source_inventory": True,
                "source_fingerprints_before_and_after": True,
                "S15_record_count_parity": True,
                "input_equals_accepted_plus_rejected": True,
                "parquet_readback_count_and_year_parity": True,
                "automatic_deduplication": False,
                "severity_or_category_transformation": False,
            },
            "output_location": (Path(output_root) / artifact_id).as_posix(),
            "files": _output_files(temporary_artifact),
        }
        _write_json(temporary_artifact / "artifact_manifest.json", output_manifest)
        if target.exists():
            raise IngestionError(f"Canonical artifact appeared during execution; refusing overwrite: {target}")
        os.replace(temporary_artifact, target)
        return target
    except Exception:
        if temporary_artifact.exists():
            shutil.rmtree(temporary_artifact)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=Path("artifacts/manifests/raw_sources.json"))
    parser.add_argument("--schema", type=Path, default=Path("configs/data_schema.yaml"))
    parser.add_argument("--profile-summary", type=Path, default=None)
    parser.add_argument("--output-root", type=Path, default=Path("data/canonical"))
    args = parser.parse_args(argv)
    profile_summary = args.profile_summary or (
        Path("results/dataset_profile") / EXPECTED_SOURCE_ID / "profiling_summary.json"
    )
    try:
        output = create_canonical_artifact(args.manifest, args.schema, profile_summary, args.output_root)
    except (IngestionError, ManifestError, OSError, csv.Error, sqlite3.Error) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    manifest = json.loads((output / "artifact_manifest.json").read_text(encoding="utf-8"))
    print(f"artifact_id={manifest['artifact_id']}")
    print(f"source_id={manifest['source_id']}")
    print(f"rows={manifest['row_count']} accepted={manifest['accepted_row_count']} rejected={manifest['rejected_row_count']}")
    print(f"validation_status={manifest['validation_status']}")
    print(f"output={output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
