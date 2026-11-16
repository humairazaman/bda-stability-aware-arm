"""Strict, streaming profiles for immutable annual TRAMS CSV source files."""

from __future__ import annotations

import argparse
import csv
import codecs
import hashlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

from bda_arm.shared.artifacts import ManifestError, inventory_sources, load_manifest, verify_manifest_sources

PROFILE_SCHEMA_VERSION = 1
PARSER_ID = "stdlib-csv-strict-utf8-v1"
SAMPLE_BYTES = 128 * 1024
HASH_CHUNK_SIZE = 1024 * 1024
EXPECTED_SOURCE_ID = "c68682b184b2bc920d65434a46573a575e9584cbe0b73b1c4ed6732f5f50db45"
DELIMITER_CANDIDATES = ",;\t|"


class ProfileError(RuntimeError):
    """Raised when a CSV cannot be profiled without guessing or data loss."""


def _hash_and_size(path: Path) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with path.open("rb") as stream:
        while chunk := stream.read(HASH_CHUNK_SIZE):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


def _physical_line_count(path: Path) -> int:
    count = 0
    last = b""
    with path.open("rb") as stream:
        while chunk := stream.read(HASH_CHUNK_SIZE):
            count += chunk.count(b"\n")
            last = chunk[-1:]
    if count and last != b"\n":
        count += 1
    elif not count and last:
        count = 1
    return count


def _dialect(path: Path, encoding: str) -> tuple[csv.Dialect, bytes]:
    with path.open("rb") as stream:
        sample_bytes = stream.read(SAMPLE_BYTES)
    try:
        decoder = codecs.getincrementaldecoder(encoding)(errors="strict")
        sample = decoder.decode(sample_bytes, final=False)
    except UnicodeDecodeError as exc:
        raise ProfileError(f"Strict {encoding} decoding failed at byte position {exc.start}: {exc.reason}") from exc
    try:
        dialect = csv.Sniffer().sniff(sample, delimiters=DELIMITER_CANDIDATES)
    except csv.Error as exc:
        # Sniffer can reject short files with intentionally inconsistent test
        # rows. A unique, parsed header width is sufficient to identify one of
        # the explicit delimiter candidates without guessing by byte frequency.
        header_widths: dict[str, int] = {}
        for delimiter in DELIMITER_CANDIDATES:
            try:
                first_record = next(csv.reader(io.StringIO(sample, newline=""), delimiter=delimiter, strict=True))
            except (csv.Error, StopIteration):
                continue
            header_widths[delimiter] = len(first_record)
        if not header_widths:
            raise ProfileError(f"Could not determine CSV delimiter from bounded sample: {exc}") from exc
        maximum = max(header_widths.values())
        winners = [delimiter for delimiter, width in header_widths.items() if width == maximum]
        if maximum <= 1 or len(winners) != 1:
            raise ProfileError(f"CSV delimiter is ambiguous in bounded sample: {header_widths}") from exc
        dialect = type("DetectedDialect", (csv.excel,), {"delimiter": winners[0]})()
    return dialect, sample_bytes


def profile_csv(path: Path | str, year: int, source_id: str, expected_sha256: str,
                expected_size_bytes: int) -> dict[str, Any]:
    """Read one CSV sequentially and return deterministic structural statistics."""
    source = Path(path)
    try:
        sha256, size_bytes = _hash_and_size(source)
        if sha256 != expected_sha256 or size_bytes != expected_size_bytes:
            raise ProfileError(f"Source fingerprint differs from manifest: {source}")
        with source.open("rb") as stream:
            prefix = stream.read(4)
        has_utf8_bom = prefix.startswith(b"\xef\xbb\xbf")
        encoding = "utf-8-sig" if has_utf8_bom else "utf-8"
        dialect, sample_bytes = _dialect(source, encoding)
        header_bytes = sample_bytes.splitlines(keepends=True)[0] if sample_bytes else b""
        header_text = header_bytes.decode(encoding, errors="strict").rstrip("\r\n")
        if not header_text:
            raise ProfileError("CSV has an empty or unreadable first header record")
        physical_lines = _physical_line_count(source)
        columns: list[str] | None = None
        empty_names: list[int] = []
        duplicate_names: list[str] = []
        missing_counts: list[int] = []
        absent_counts: list[int] = []
        nonempty_counts: list[int] = []
        whitespace_counts: list[int] = []
        record_count = 0
        malformed_records: list[dict[str, int]] = []
        multiline_records = 0
        max_record_physical_lines = 0
        previous_line = 0

        try:
            with source.open("r", encoding=encoding, errors="strict", newline="") as text_stream:
                reader = csv.reader(text_stream, dialect=dialect, strict=True)
                try:
                    raw_header = next(reader)
                except StopIteration as exc:
                    raise ProfileError("CSV contains no header record") from exc
                columns = raw_header
                if not columns:
                    raise ProfileError("CSV has an empty header record")
                empty_names = [index for index, name in enumerate(columns) if name == ""]
                seen: set[str] = set()
                for name in columns:
                    if name in seen and name not in duplicate_names:
                        duplicate_names.append(name)
                    seen.add(name)
                missing_counts = [0] * len(columns)
                absent_counts = [0] * len(columns)
                nonempty_counts = [0] * len(columns)
                whitespace_counts = [0] * len(columns)
                previous_line = reader.line_num
                for row in reader:
                    record_count += 1
                    line_delta = reader.line_num - previous_line
                    previous_line = reader.line_num
                    max_record_physical_lines = max(max_record_physical_lines, line_delta)
                    if line_delta > 1:
                        multiline_records += 1
                    if len(row) != len(columns):
                        malformed_records.append({"record_number": record_count, "physical_line_end": reader.line_num,
                                                  "observed_fields": len(row), "expected_fields": len(columns)})
                    for index in range(len(columns)):
                        if index >= len(row):
                            absent_counts[index] += 1
                            missing_counts[index] += 1
                        elif row[index] == "":
                            missing_counts[index] += 1
                        else:
                            nonempty_counts[index] += 1
                            if row[index].strip() == "":
                                whitespace_counts[index] += 1
        except UnicodeDecodeError as exc:
            raise ProfileError(f"Strict {encoding} decoding failed at byte position {exc.start}: {exc.reason}") from exc
        except csv.Error as exc:
            raise ProfileError(f"Strict CSV parsing failed near physical line {getattr(reader, 'line_num', 'unknown')}: {exc}") from exc
    except OSError as exc:
        raise ProfileError(f"Cannot read source file {source}: {exc}") from exc

    assert columns is not None
    status = "PARTIAL_MALFORMED_WIDTHS" if malformed_records else "VERIFIED"
    return {
        "year": year,
        "filename": source.name,
        "source_location": source.resolve().as_posix(),
        "source_id": source_id,
        "size_bytes": size_bytes,
        "sha256": sha256,
        "encoding": encoding,
        "encoding_confidence": "HIGH: complete strict UTF-8 decode succeeded" if not has_utf8_bom else "HIGH: UTF-8 BOM detected and complete strict UTF-8 decode succeeded",
        "utf8_bom": has_utf8_bom,
        "header_record_number": 1,
        "header_bytes_hex": header_bytes.hex(),
        "header_text_sample": header_text,
        "delimiter": "\\t" if dialect.delimiter == "\t" else dialect.delimiter,
        "quotechar": dialect.quotechar,
        "doublequote": dialect.doublequote,
        "escapechar": dialect.escapechar,
        "skipinitialspace": dialect.skipinitialspace,
        "quoting": dialect.quoting,
        "column_count": len(columns),
        "columns": columns,
        "parsed_data_record_count": record_count,
        "physical_line_count": physical_lines,
        "missing_or_empty_field_counts": missing_counts,
        "absent_field_counts": absent_counts,
        "nonempty_field_counts": nonempty_counts,
        "whitespace_only_field_counts": whitespace_counts,
        "empty_column_name_positions_zero_based": empty_names,
        "duplicate_column_names": duplicate_names,
        "malformed_record_count": len(malformed_records),
        "malformed_records": malformed_records,
        "multiline_quoted_record_count": multiline_records,
        "max_physical_lines_per_logical_record": max_record_physical_lines,
        "validation_status": status,
        "parser_id": PARSER_ID,
        "parser_settings": {
            "encoding_errors": "strict",
            "csv_strict": True,
            "newline": "",
            "delimiter_candidates": list(DELIMITER_CANDIDATES),
            "sniffer_sample_bytes_max": SAMPLE_BYTES,
            "record_count_unit": "logical CSV records excluding first header record",
            "empty_definition": "zero-length parsed field; whitespace-only values counted separately and retained",
        },
    }


def compare_schemas(profiles: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare exact names/order and provide only conservative rename candidates."""
    if not profiles:
        raise ProfileError("At least one yearly profile is required")
    years = [profile["year"] for profile in profiles]
    if len(years) != len(set(years)):
        raise ProfileError("Yearly profiles must have unique year mappings")
    names_by_year = {str(profile["year"]): profile["columns"] for profile in profiles}
    sets = [set(columns) for columns in names_by_year.values()]
    common = sorted(set.intersection(*sets))
    union = sorted(set.union(*sets))
    membership = {name: [int(year) for year, names in names_by_year.items() if name in names] for name in union}
    order_by_year = {year: columns for year, columns in names_by_year.items()}
    common_orders = {year: [name for name in columns if name in common] for year, columns in names_by_year.items()}
    order_differences = {year: order for year, order in common_orders.items() if order != common_orders[next(iter(common_orders))]}
    normalized: dict[str, list[str]] = {}
    for name in union:
        key = "".join(character.lower() for character in name if character.isalnum())
        normalized.setdefault(key, []).append(name)
    rename_candidates = [
        {"normalized_key": key, "observed_names": sorted(set(names)), "years": {
            name: [int(year) for year, columns in names_by_year.items() if name in columns] for name in sorted(set(names))
        }, "manual_semantic_validation_required": True}
        for key, names in sorted(normalized.items())
        if key and len(set(names)) > 1
    ]
    return {
        "schema_comparison_version": 1,
        "years": years,
        "columns_common_to_all_years": common,
        "columns_missing_by_year": {year: sorted(set(union) - set(columns)) for year, columns in names_by_year.items()},
        "column_year_membership": membership,
        "column_order_by_year": order_by_year,
        "column_order_reference_year": years[0],
        "common_column_order_differences": order_differences,
        "possible_renamed_column_candidates": rename_candidates,
        "semantic_equivalence_assumed": False,
    }


def _csv_bytes(rows: list[dict[str, Any]], fieldnames: list[str]) -> bytes:
    stream = io.StringIO(newline="")
    writer = csv.DictWriter(stream, fieldnames=fieldnames, lineterminator="\n", extrasaction="raise")
    writer.writeheader()
    writer.writerows(rows)
    return stream.getvalue().encode("utf-8")


def _output_payloads(profiles: list[dict[str, Any]], schema: dict[str, Any], source_id: str) -> dict[str, bytes]:
    summary = {
        "profile_schema_version": PROFILE_SCHEMA_VERSION,
        "source_id": source_id,
        "parser_id": PARSER_ID,
        "source_count": len(profiles),
        "overall_status": "VERIFIED" if all(item["validation_status"] == "VERIFIED" for item in profiles) else "PARTIAL",
        "total_parsed_data_records": sum(item["parsed_data_record_count"] for item in profiles),
        "years": [item["year"] for item in profiles],
        "paper_national_record_target": 129033,
        "difference_from_paper_national_record_target": sum(item["parsed_data_record_count"] for item in profiles) - 129033,
        "paper_source_attribute_target": 37,
        "observed_column_counts_by_year": {str(item["year"]): item["column_count"] for item in profiles},
        "source_fingerprints_verified_before_and_after_profile": True,
        "profiles": profiles,
        "cross_year_schema": schema,
    }
    yearly_columns = ["year", "filename", "size_bytes", "sha256", "encoding", "utf8_bom", "delimiter", "column_count",
                      "parsed_data_record_count", "physical_line_count", "malformed_record_count", "multiline_quoted_record_count",
                      "duplicate_column_names", "empty_column_name_positions_zero_based", "validation_status"]
    yearly_rows = [{key: json.dumps(item[key], ensure_ascii=False, separators=(",", ":")) if isinstance(item[key], (list, dict)) else item[key]
                    for key in yearly_columns} for item in profiles]
    column_rows: list[dict[str, Any]] = []
    for item in profiles:
        for index, name in enumerate(item["columns"]):
            column_rows.append({"year": item["year"], "column_position_zero_based": index, "original_column_name": name,
                                "missing_or_empty_count": item["missing_or_empty_field_counts"][index],
                                "absent_field_count": item["absent_field_counts"][index],
                                "nonempty_count": item["nonempty_field_counts"][index],
                                "whitespace_only_count": item["whitespace_only_field_counts"][index]})
    column_names = ["year", "column_position_zero_based", "original_column_name", "missing_or_empty_count", "absent_field_count", "nonempty_count", "whitespace_only_count"]
    return {
        "yearly_profile.csv": _csv_bytes(yearly_rows, yearly_columns),
        "column_profile.csv": _csv_bytes(column_rows, column_names),
        "cross_year_schema.json": (json.dumps(schema, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8"),
        "profiling_summary.json": (json.dumps(summary, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8"),
    }


def write_profile_outputs(profiles: list[dict[str, Any]], schema: dict[str, Any], output_root: Path | str,
                          source_id: str) -> Path:
    """Write deterministic outputs to a source-ID directory, refusing conflicts."""
    output_dir = Path(output_root) / source_id
    payloads = _output_payloads(profiles, schema, source_id)
    output_dir.mkdir(parents=True, exist_ok=True)
    summary_path = output_dir / "profiling_summary.json"
    existing_outputs = list(output_dir.iterdir())
    if existing_outputs:
        if not summary_path.is_file():
            raise ProfileError(f"Existing profile directory has no source identity summary; refusing overwrite: {output_dir}")
        try:
            existing_summary = json.loads(summary_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ProfileError(f"Existing profile summary is unreadable; refusing overwrite: {summary_path}") from exc
        if existing_summary.get("source_id") != source_id:
            raise ProfileError(f"Existing profile directory has a different source fingerprint; refusing overwrite: {output_dir}")
    for filename, payload in payloads.items():
        output = output_dir / filename
        if output.exists():
            if not output.is_file():
                raise ProfileError(f"Profile output path is not a regular file: {output}")
            if output.read_bytes() == payload:
                continue
        fd, temporary_name = tempfile.mkstemp(prefix=f".{filename}.", suffix=".tmp", dir=output_dir)
        temporary = Path(temporary_name)
        try:
            with os.fdopen(fd, "wb") as stream:
                stream.write(payload)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, output)
        except OSError as exc:
            temporary.unlink(missing_ok=True)
            raise ProfileError(f"Cannot write profile output {output}: {exc}") from exc
    return output_dir


def profile_manifest(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    if manifest.get("source_id") != EXPECTED_SOURCE_ID:
        raise ProfileError(f"Source ID does not match the approved STEP-09 input: {manifest.get('source_id')}")
    source_directories = {Path(item["source_location"]).parent for item in manifest["sources"]}
    if len(source_directories) != 1:
        raise ProfileError("Manifest sources do not share one raw directory")
    first_source = manifest["sources"][0]
    relative_source_path = Path(first_source["relative_path"])
    project_root = Path(first_source["source_location"]).resolve()
    for _ in relative_source_path.parts:
        project_root = project_root.parent
    inventory_directory = project_root / relative_source_path.parent
    if inventory_directory.resolve() != next(iter(source_directories)).resolve():
        raise ProfileError("Manifest relative paths do not resolve to their source locations")
    # Preserve the relative path representation used by the manifest source ID.
    inventory = inventory_sources(relative_source_path.parent)
    if inventory["source_id"] != manifest["source_id"]:
        raise ProfileError("Exact raw directory inventory differs from the approved source manifest")
    profiles = []
    for source in manifest["sources"]:
        try:
            profiles.append(profile_csv(source["source_location"], source["year"], manifest["source_id"],
                                        source["sha256"], source["size_bytes"]))
        except ProfileError as exc:
            raise ProfileError(f"{source['filename']} (year {source['year']}) profile failed: {exc}") from exc
    verify_manifest_sources(manifest)
    final_inventory = inventory_sources(relative_source_path.parent)
    if final_inventory["source_id"] != manifest["source_id"]:
        raise ProfileError("Raw directory inventory changed during profiling")
    return profiles


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output-root", type=Path, default=Path("results/dataset_profile"))
    args = parser.parse_args(argv)
    try:
        manifest = load_manifest(args.manifest)
        profiles = profile_manifest(manifest)
        schema = compare_schemas(profiles)
        output_dir = write_profile_outputs(profiles, schema, args.output_root, manifest["source_id"])
    except (ManifestError, ProfileError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    total = sum(item["parsed_data_record_count"] for item in profiles)
    print(f"source_id={manifest['source_id']}")
    print(f"total_parsed_data_records={total}")
    for item in profiles:
        print(f"{item['year']} records={item['parsed_data_record_count']} columns={item['column_count']} encoding={item['encoding']} malformed={item['malformed_record_count']} multiline={item['multiline_quoted_record_count']} status={item['validation_status']}")
    print(f"output_dir={output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
