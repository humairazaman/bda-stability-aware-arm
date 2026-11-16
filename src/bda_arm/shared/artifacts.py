"""Create and validate a deterministic manifest for immutable source files."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import stat
import sys
import tempfile
from pathlib import Path
from typing import Any

MANIFEST_SCHEMA_VERSION = 1
EXPECTED_YEARS = tuple(range(2019, 2025))
CHUNK_SIZE = 1024 * 1024
UNKNOWN = "UNKNOWN"


class ManifestError(RuntimeError):
    """Raised when source files or a provenance manifest fail validation."""


def _expected_filename(year: int) -> str:
    return f"accident{year}.csv"


def _stat_signature(path: Path) -> tuple[int, int, int, int]:
    info = path.stat(follow_symlinks=False)
    if not stat.S_ISREG(info.st_mode):
        raise ManifestError(f"Source is not a regular file: {path}")
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns


def _hash_file(path: Path) -> tuple[int, str]:
    digest = hashlib.sha256()
    size = 0
    try:
        with path.open("rb") as stream:
            while chunk := stream.read(CHUNK_SIZE):
                digest.update(chunk)
                size += len(chunk)
    except OSError as exc:
        raise ManifestError(f"Cannot read source file {path}: {exc}") from exc
    return size, digest.hexdigest()


def inventory_sources(raw_dir: Path | str) -> dict[str, Any]:
    """Hash the exact expected annual files without parsing their contents."""
    root = Path(raw_dir)
    try:
        if not root.is_dir():
            raise ManifestError(f"Raw source directory is missing or not a directory: {root}")
        entries = list(root.iterdir())
    except OSError as exc:
        raise ManifestError(f"Cannot inspect raw source directory {root}: {exc}") from exc

    expected = {_expected_filename(year): year for year in EXPECTED_YEARS}
    actual_names = {entry.name for entry in entries}
    missing = sorted(set(expected) - actual_names)
    unexpected = sorted(actual_names - set(expected))
    if missing or unexpected:
        details = []
        if missing:
            details.append(f"missing files: {', '.join(missing)}")
        if unexpected:
            details.append(f"unexpected entries: {', '.join(unexpected)}")
        raise ManifestError("Raw source inventory mismatch (" + "; ".join(details) + ")")

    sources: list[dict[str, Any]] = []
    for filename, year in sorted(expected.items(), key=lambda item: item[1]):
        path = root / filename
        try:
            before = _stat_signature(path)
            size_bytes, sha256 = _hash_file(path)
            after = _stat_signature(path)
        except OSError as exc:
            raise ManifestError(f"Cannot inspect source file {path}: {exc}") from exc
        if before != after or size_bytes != before[2]:
            raise ManifestError(f"Source changed while being hashed: {path}")
        if size_bytes == 0:
            raise ManifestError(f"Source file is empty: {path}")
        sources.append(
            {
                "year": year,
                "filename": filename,
                "source_location": path.resolve().as_posix(),
                "relative_path": path.as_posix(),
                "size_bytes": size_bytes,
                "sha256": sha256,
                "source_url": UNKNOWN,
                "acquisition_date": UNKNOWN,
            }
        )

    _validate_sources(sources)
    identity_records = [
        {
            "year": item["year"],
            "path": item["relative_path"],
            "size_bytes": item["size_bytes"],
            "sha256": item["sha256"],
        }
        for item in sources
    ]
    canonical = json.dumps(
        identity_records,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    return {
        "manifest_schema_version": MANIFEST_SCHEMA_VERSION,
        "source_id": hashlib.sha256(canonical).hexdigest(),
        "source_count": len(sources),
        "sources": sources,
    }


def _validate_sources(sources: Any) -> None:
    if not isinstance(sources, list) or len(sources) != len(EXPECTED_YEARS):
        raise ManifestError("Manifest must contain exactly six source records")
    years = [item.get("year") for item in sources if isinstance(item, dict)]
    if len(years) != len(sources) or sorted(years) != list(EXPECTED_YEARS):
        raise ManifestError("Manifest year mappings must be unique and cover 2019–2024")
    filenames = [item.get("filename") for item in sources]
    if len(set(filenames)) != len(filenames):
        raise ManifestError("Manifest filenames must be unique")
    for item in sources:
        year = item["year"]
        if item.get("filename") != _expected_filename(year):
            raise ManifestError(f"Year {year} is mapped to an unexpected filename")
        if not isinstance(item.get("size_bytes"), int) or item["size_bytes"] <= 0:
            raise ManifestError(f"Invalid file size for {item.get('filename')}")
        digest = item.get("sha256")
        if not isinstance(digest, str) or len(digest) != 64:
            raise ManifestError(f"Invalid SHA-256 for {item.get('filename')}")
        try:
            int(digest, 16)
        except ValueError as exc:
            raise ManifestError(f"Invalid SHA-256 for {item.get('filename')}") from exc
        for field in ("relative_path", "source_location", "source_url", "acquisition_date"):
            if not isinstance(item.get(field), str) or not item[field]:
                raise ManifestError(f"Missing {field} for {item.get('filename')}")


def validate_manifest(manifest: Any) -> None:
    """Validate required fields, exact year mappings, and deterministic source ID."""
    if not isinstance(manifest, dict):
        raise ManifestError("Manifest root must be a JSON object")
    if manifest.get("manifest_schema_version") != MANIFEST_SCHEMA_VERSION:
        raise ManifestError("Unsupported manifest schema version")
    if manifest.get("source_count") != len(EXPECTED_YEARS):
        raise ManifestError("Manifest source_count must equal six")
    sources = manifest.get("sources")
    _validate_sources(sources)
    if manifest["source_count"] != len(sources):
        raise ManifestError("source_count does not match sources list")
    identity_records = [
        {
            "year": item["year"],
            "path": item["relative_path"],
            "size_bytes": item["size_bytes"],
            "sha256": item["sha256"],
        }
        for item in sources
    ]
    canonical = json.dumps(
        identity_records,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    ).encode("utf-8")
    if manifest.get("source_id") != hashlib.sha256(canonical).hexdigest():
        raise ManifestError("source_id does not match canonical source fingerprints")


def verify_manifest_sources(manifest: dict[str, Any]) -> None:
    """Rehash all manifest sources and fail if any fingerprint has changed."""
    validate_manifest(manifest)
    for item in manifest["sources"]:
        path = Path(item["source_location"])
        try:
            before = _stat_signature(path)
            size_bytes, sha256 = _hash_file(path)
            after = _stat_signature(path)
        except OSError as exc:
            raise ManifestError(f"Cannot verify source {path}: {exc}") from exc
        if before != after or size_bytes != item["size_bytes"] or sha256 != item["sha256"]:
            raise ManifestError(f"Source fingerprint changed: {path}")


def write_manifest(manifest: dict[str, Any], output_path: Path | str) -> None:
    """Atomically write a deterministic manifest; refuse conflicting overwrite."""
    validate_manifest(manifest)
    output = Path(output_path)
    output.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(manifest, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    if output.exists():
        try:
            existing = json.loads(output.read_text(encoding="utf-8"))
            validate_manifest(existing)
        except (OSError, json.JSONDecodeError, ManifestError) as exc:
            raise ManifestError(f"Existing output is not a valid manifest; refusing overwrite: {output}") from exc
        if existing != manifest:
            raise ManifestError(f"Existing manifest has a different source fingerprint; refusing overwrite: {output}")
        return

    fd, temporary_name = tempfile.mkstemp(prefix=f".{output.name}.", suffix=".tmp", dir=output.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, output)
    except OSError as exc:
        temporary.unlink(missing_ok=True)
        raise ManifestError(f"Cannot write manifest {output}: {exc}") from exc


def load_manifest(path: Path | str) -> dict[str, Any]:
    try:
        manifest = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestError(f"Cannot load manifest {path}: {exc}") from exc
    validate_manifest(manifest)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    inventory = subparsers.add_parser("inventory", help="hash the six expected annual CSV files")
    inventory.add_argument("--raw-dir", required=True, type=Path)
    inventory.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        manifest = inventory_sources(args.raw_dir)
        write_manifest(manifest, args.output)
        verify_manifest_sources(manifest)
    except ManifestError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    print(f"source_id={manifest['source_id']}")
    print(f"sources={manifest['source_count']}")
    print(f"manifest={args.output}")
    for item in manifest["sources"]:
        print(f"{item['year']} {item['size_bytes']} {item['sha256']} {item['filename']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
