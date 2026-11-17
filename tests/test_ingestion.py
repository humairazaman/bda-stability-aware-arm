"""Synthetic tests for lossless canonical ingestion and event identity audits."""

import json
import tempfile
import unittest
from pathlib import Path

from bda_arm.shared.ingestion import (
    EventIdentityAudit,
    IngestionError,
    canonicalize_record,
    iter_csv_records,
    stable_source_row_id,
    validate_schema_against_profiles,
    validate_schema_config,
)


def small_schema():
    years = [str(year) for year in range(2019, 2025)]
    columns = {
        "province_source": {year: "province" for year in years},
        "source_event_id": {year: ("ACC_CODE" if year != "2019" else None) for year in years},
    }
    return {
        "schema_id": "synthetic-v1",
        "schema_version": 1,
        "source_id": "a" * 64,
        "expected_years": list(range(2019, 2025)),
        "generated_fields": {
            "source_id": {"type": "string"},
            "source_year": {"type": "integer"},
            "source_filename": {"type": "string"},
            "source_record_number": {"type": "long"},
            "source_row_id": {"type": "string"},
            "row_quality_flags_json": {"type": "string"},
            "raw_fields_json": {"type": "string"},
        },
        "fields": {
            name: {
                "type": "string",
                "source_columns_by_year": mapping,
                "production_mapping_allowed_by_year": {
                    year: (mapping[year] is not None) for year in years
                },
            }
            for name, mapping in columns.items()
        },
    }


class IngestionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.config = small_schema()

    def test_source_row_ids_are_stable_and_record_specific(self):
        first = stable_source_row_id("a" * 64, 2020, 1)
        self.assertEqual(first, stable_source_row_id("a" * 64, 2020, 1))
        self.assertNotEqual(first, stable_source_row_id("a" * 64, 2020, 2))
        self.assertNotEqual(first, stable_source_row_id("a" * 64, 2021, 1))

    def test_per_year_source_mapping_retains_original_event_id(self):
        row = canonicalize_record("a" * 64, 2020, "accident2020.csv", 1,
                                  ["province", "ACC_CODE"], ["Bangkok", "0042"], self.config)
        self.assertEqual(row["province_source"], "Bangkok")
        self.assertEqual(row["source_event_id"], "0042")

    def test_missing_canonical_source_field_is_null_not_zero(self):
        row = canonicalize_record("a" * 64, 2019, "accident2019.csv", 1,
                                  ["province"], ["Bangkok"], self.config)
        self.assertIsNone(row["source_event_id"])
        self.assertEqual(row["province_source"], "Bangkok")

    def test_duplicate_event_ids_are_audited_without_deduplication(self):
        db_path = self.root / "identity.sqlite3"
        audit = EventIdentityAudit(db_path, self.config)
        audit.add(2020, 1, ["province", "ACC_CODE"], ["Bangkok", "X1"])
        audit.add(2020, 2, ["province", "ACC_CODE"], ["Chonburi", "X1"])
        audit.add(2020, 3, ["province", "ACC_CODE"], ["Bangkok", "X2"])
        result = audit.summary({})
        audit.close()
        self.assertEqual(result["yearly"]["2020"]["rows_audited"], 3)
        self.assertEqual(result["yearly"]["2020"]["duplicate_id_groups"], 1)
        self.assertEqual(result["yearly"]["2020"]["duplicate_id_excess_rows"], 1)
        self.assertEqual(result["yearly"]["2020"]["duplicate_id_groups_with_different_raw_rows"], 1)
        self.assertEqual(result["same_year_duplicate_id_examples_limit_20"]["2020"][0]["source_record_numbers"], [1, 2])

    def test_all_empty_row_is_flagged_and_preserved(self):
        row = canonicalize_record("a" * 64, 2019, "accident2019.csv", 1,
                                  ["province", "count"], ["", ""], self.config)
        self.assertEqual(json.loads(row["row_quality_flags_json"]), ["all_fields_empty"])
        self.assertEqual(json.loads(row["raw_fields_json"]), {"province": "", "count": ""})

    def test_schema_differences_and_year_specific_mappings_validate(self):
        profiles = {}
        for year in range(2019, 2025):
            columns = ["province"] if year == 2019 else ["province", "ACC_CODE"]
            profiles[str(year)] = {
                "columns": columns,
                "column_count": len(columns),
                "encoding": "utf-8-sig",
                "delimiter": ",",
                "malformed_record_count": 0,
            }
        manifest = {"source_id": "a" * 64}
        validate_schema_config(self.config)
        validate_schema_against_profiles(self.config, manifest, profiles)

    def test_utf8_bom_is_handled_by_the_reusable_reader(self):
        path = self.root / "thai.csv"
        path.write_bytes("จังหวัด,value\nกรุงเทพมหานคร,1\n".encode("utf-8-sig"))
        records = list(iter_csv_records(path))
        self.assertEqual(records[0][0], ["จังหวัด", "value"])
        self.assertEqual(records[0][1], 1)
        self.assertEqual(records[0][2], ["กรุงเทพมหานคร", "1"])

    def test_no_silent_row_loss_and_provenance_are_preserved(self):
        headers = ["province", "ACC_CODE"]
        data = [["Bangkok", "A1"], ["Bangkok", "A2"]]
        output = [canonicalize_record("a" * 64, 2020, "accident2020.csv", i, headers, row, self.config)
                  for i, row in enumerate(data, start=1)]
        self.assertEqual(len(output), len(data))
        self.assertEqual([row["source_record_number"] for row in output], [1, 2])
        self.assertEqual(len({row["source_row_id"] for row in output}), 2)
        self.assertEqual(json.loads(output[0]["raw_fields_json"]), {"province": "Bangkok", "ACC_CODE": "A1"})

    def test_repeated_canonicalization_is_deterministic(self):
        kwargs = ("a" * 64, 2021, "accident2021.csv", 8, ["province", "ACC_CODE"], ["A", "B"], self.config)
        one = json.dumps(canonicalize_record(*kwargs), ensure_ascii=False, separators=(",", ":"))
        two = json.dumps(canonicalize_record(*kwargs), ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(one, two)

    def test_invalid_enabled_mapping_is_rejected(self):
        invalid = small_schema()
        invalid["fields"]["province_source"]["source_columns_by_year"]["2019"] = None
        with self.assertRaisesRegex(IngestionError, "requires exactly one source column"):
            validate_schema_config(invalid)

    def test_mapping_to_unobserved_column_is_rejected(self):
        profiles = {
            str(year): {
                "columns": ["province"],
                "column_count": 1,
                "encoding": "utf-8-sig",
                "delimiter": ",",
                "malformed_record_count": 0,
            }
            for year in range(2019, 2025)
        }
        manifest = {"source_id": "a" * 64}
        with self.assertRaisesRegex(IngestionError, r"source column\(s\) missing"):
            validate_schema_against_profiles(self.config, manifest, profiles)


if __name__ == "__main__":
    unittest.main()
