"""Synthetic tests for strict streaming CSV profiling."""

import hashlib
import tempfile
import unittest
from pathlib import Path

from bda_arm.shared.dataset_profile import ProfileError, compare_schemas, profile_csv


class DatasetProfileTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def profile(self, name: str, content: bytes, year: int = 2019):
        path = self.root / name
        path.write_bytes(content)
        return profile_csv(path, year, "synthetic-source", hashlib.sha256(content).hexdigest(), len(content))

    def test_standard_valid_csv_counts_logical_records(self):
        result = self.profile("valid.csv", b"id,name\n1,A\n2,B\n")
        self.assertEqual(result["column_count"], 2)
        self.assertEqual(result["parsed_data_record_count"], 2)
        self.assertEqual(result["physical_line_count"], 3)
        self.assertEqual(result["validation_status"], "VERIFIED")

    def test_utf8_bom_is_detected_and_removed_from_first_header_name(self):
        result = self.profile("bom.csv", b"\xef\xbb\xbfname,value\nThai,1\n")
        self.assertTrue(result["utf8_bom"])
        self.assertEqual(result["encoding"], "utf-8-sig")
        self.assertEqual(result["columns"], ["name", "value"])

    def test_quoted_commas_are_preserved(self):
        result = self.profile("quoted.csv", b"id,note\n1,\"a,b\"\n")
        self.assertEqual(result["parsed_data_record_count"], 1)
        self.assertEqual(result["malformed_record_count"], 0)

    def test_multiline_quoted_fields_are_counted_as_one_record(self):
        result = self.profile("multiline.csv", b"id,note\n1,\"line one\nline two\"\n")
        self.assertEqual(result["parsed_data_record_count"], 1)
        self.assertEqual(result["multiline_quoted_record_count"], 1)
        self.assertEqual(result["physical_line_count"], 3)

    def test_empty_missing_and_whitespace_fields_are_distinguished(self):
        result = self.profile("missing.csv", b"a,b\n,   \n1\n")
        self.assertEqual(result["parsed_data_record_count"], 2)
        self.assertEqual(result["missing_or_empty_field_counts"], [1, 1])
        self.assertEqual(result["absent_field_counts"], [0, 1])
        self.assertEqual(result["nonempty_field_counts"], [1, 1])
        self.assertEqual(result["whitespace_only_field_counts"], [0, 1])
        self.assertEqual(result["malformed_record_count"], 1)

    def test_duplicate_and_empty_column_names_are_reported(self):
        result = self.profile("headers.csv", b"a,a,\n1,2,3\n")
        self.assertEqual(result["duplicate_column_names"], ["a"])
        self.assertEqual(result["empty_column_name_positions_zero_based"], [2])

    def test_unequal_field_counts_are_not_silently_discarded(self):
        result = self.profile("width.csv", b"a,b\n1,2\n3,4,5\n")
        self.assertEqual(result["parsed_data_record_count"], 2)
        self.assertEqual(result["malformed_record_count"], 1)
        self.assertEqual(result["validation_status"], "PARTIAL_MALFORMED_WIDTHS")
        self.assertEqual(result["malformed_records"][0]["observed_fields"], 3)

    def test_invalid_encoding_fails_instead_of_replacing_bytes(self):
        content = b"name,value\n\xff,1\n"
        path = self.root / "invalid.csv"
        path.write_bytes(content)
        with self.assertRaisesRegex(ProfileError, "Strict utf-8 decoding failed"):
            profile_csv(path, 2019, "synthetic-source", hashlib.sha256(content).hexdigest(), len(content))

    def test_schema_differences_and_conservative_rename_candidates(self):
        profiles = [
            {"year": 2019, "columns": ["Accident ID", "Province"]},
            {"year": 2020, "columns": ["accident_id", "Province", "Weather"]},
        ]
        result = compare_schemas(profiles)
        self.assertEqual(result["columns_common_to_all_years"], ["Province"])
        self.assertEqual(result["columns_missing_by_year"]["2019"], ["Weather", "accident_id"])
        self.assertEqual(len(result["possible_renamed_column_candidates"]), 1)
        self.assertTrue(result["possible_renamed_column_candidates"][0]["manual_semantic_validation_required"])

    def test_manifest_fingerprint_mismatch_fails_before_parsing(self):
        content = b"a,b\n1,2\n"
        path = self.root / "changed.csv"
        path.write_bytes(content)
        with self.assertRaisesRegex(ProfileError, "fingerprint differs"):
            profile_csv(path, 2019, "synthetic-source", "0" * 64, len(content))


if __name__ == "__main__":
    unittest.main()
