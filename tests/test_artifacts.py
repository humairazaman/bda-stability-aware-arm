"""Tests for deterministic immutable source inventory manifests."""

import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from bda_arm.shared.artifacts import (
    ManifestError,
    inventory_sources,
    validate_manifest,
    verify_manifest_sources,
    write_manifest,
)


class SourceManifestTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name) / "raw"
        self.root.mkdir()
        for year in range(2019, 2025):
            (self.root / f"accident{year}.csv").write_bytes(f"source-{year}\n".encode())

    def test_inventory_records_hash_and_unknown_provenance(self):
        manifest = inventory_sources(self.root)
        validate_manifest(manifest)
        self.assertEqual(manifest["source_count"], 6)
        self.assertEqual([item["year"] for item in manifest["sources"]], list(range(2019, 2025)))
        for item in manifest["sources"]:
            data = (self.root / item["filename"]).read_bytes()
            self.assertEqual(item["sha256"], hashlib.sha256(data).hexdigest())
            self.assertEqual(item["size_bytes"], len(data))
            self.assertEqual(item["source_url"], "UNKNOWN")
            self.assertEqual(item["acquisition_date"], "UNKNOWN")

    def test_generation_is_deterministic_and_safe_to_repeat(self):
        first = inventory_sources(self.root)
        second = inventory_sources(self.root)
        self.assertEqual(first, second)
        output = Path(self.temporary.name) / "manifest.json"
        write_manifest(first, output)
        original = output.read_bytes()
        write_manifest(second, output)
        self.assertEqual(output.read_bytes(), original)
        self.assertEqual(json.loads(original), first)

    def test_missing_and_unexpected_entries_fail_closed(self):
        (self.root / "accident2024.csv").unlink()
        with self.assertRaisesRegex(ManifestError, "missing files"):
            inventory_sources(self.root)
        (self.root / "accident2024.csv").write_bytes(b"2024\n")
        (self.root / "notes.txt").write_text("unexpected")
        with self.assertRaisesRegex(ManifestError, "unexpected entries"):
            inventory_sources(self.root)

    def test_duplicate_year_or_invalid_source_id_is_rejected(self):
        manifest = inventory_sources(self.root)
        manifest["sources"][1]["year"] = manifest["sources"][0]["year"]
        with self.assertRaises(ManifestError):
            validate_manifest(manifest)

    def test_changed_source_fingerprint_is_rejected(self):
        manifest = inventory_sources(self.root)
        (self.root / "accident2019.csv").write_bytes(b"changed\n")
        with self.assertRaisesRegex(ManifestError, "fingerprint changed"):
            verify_manifest_sources(manifest)

    def test_conflicting_manifest_is_not_overwritten(self):
        manifest = inventory_sources(self.root)
        output = Path(self.temporary.name) / "manifest.json"
        write_manifest(manifest, output)
        original = output.read_bytes()
        (self.root / "accident2019.csv").write_bytes(b"new content\n")
        changed = inventory_sources(self.root)
        with self.assertRaisesRegex(ManifestError, "different source fingerprint"):
            write_manifest(changed, output)
        self.assertEqual(output.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
