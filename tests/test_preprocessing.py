"""Synthetic tests for the independent, source-preserving paper preprocessing rules."""

import unittest

from bda_arm.shared.preprocessing import (
    classify_severity,
    identity_category_token,
    map_raw_category,
    parse_occurrence_date,
    parse_time_bin,
    strict_nonnegative_count,
)


class PreprocessingTests(unittest.TestCase):
    def test_count_parser_does_not_convert_missing_or_malformed_values_to_zero(self):
        self.assertEqual(strict_nonnegative_count("0"), 0)
        self.assertEqual(strict_nonnegative_count("007"), 7)
        for value in (None, "", " ", "-1", "1.0", "1,000"):
            with self.subTest(value=value):
                self.assertIsNone(strict_nonnegative_count(value))

    def test_severity_priority_and_mixed_outcome_flags(self):
        self.assertEqual(classify_severity("1", "2", "3"), ("FATAL", "classified_complete_counts", True, False))
        self.assertEqual(classify_severity("0", "2", "3"), ("MAJOR", "classified_complete_counts", False, True))
        self.assertEqual(classify_severity("0", "0", "0"), ("MINOR", "classified_complete_counts", False, False))

    def test_incomplete_outcomes_remain_unclassified_not_zero_filled(self):
        label, status, _, _ = classify_severity("0", None, "0")
        self.assertIsNone(label)
        self.assertEqual(status, "incomplete_or_invalid_outcome_counts")

    def test_dmy_iso_and_excel_serial_dates(self):
        self.assertEqual(parse_occurrence_date("13/04/2019", 2019), (4, "valid", "2019-04-13"))
        self.assertEqual(parse_occurrence_date("2021-09-02", 2021), (9, "valid", "2021-09-02"))
        self.assertEqual(parse_occurrence_date("45395", 2024), (4, "valid", "2024-04-13"))

    def test_missing_invalid_and_year_mismatch_dates_are_distinguished(self):
        self.assertEqual(parse_occurrence_date("", 2020)[:2], (None, "missing"))
        self.assertEqual(parse_occurrence_date("31/02/2020", 2020)[:2], (None, "invalid_date"))
        self.assertEqual(parse_occurrence_date("1/1/2021", 2020)[:2], (None, "filename_year_mismatch"))
        self.assertEqual(parse_occurrence_date("45395", 2023)[:2], (None, "unsupported_date_representation"))

    def test_paper_time_bin_boundaries_and_excel_fraction(self):
        self.assertEqual(parse_time_bin("00:00")[:2], ("TIME_T1", "valid"))
        self.assertEqual(parse_time_bin("03:00")[:2], ("TIME_T1", "valid"))
        self.assertEqual(parse_time_bin("03:01")[:2], ("TIME_T2", "valid"))
        self.assertEqual(parse_time_bin("06:01")[:2], ("TIME_T3", "valid"))
        self.assertEqual(parse_time_bin("24:00")[:2], ("TIME_T8", "valid"))
        self.assertEqual(parse_time_bin("0.458333333")[:2], ("TIME_T4", "valid"))

    def test_invalid_and_unresolved_time_values_are_not_guessed(self):
        self.assertEqual(parse_time_bin("24:01")[:2], (None, "invalid_clock"))
        self.assertEqual(parse_time_bin("0.458")[:2], (None, "subminute_excel_time_unresolved"))
        self.assertEqual(parse_time_bin("noon")[:2], (None, "unsupported_time_representation"))

    def test_exact_identity_categories_are_stable_and_feature_prefixed(self):
        first = identity_category_token("cause", "ขับรถเร็ว")
        self.assertEqual(first, identity_category_token("cause", "ขับรถเร็ว"))
        self.assertTrue(first.startswith("CAUSE_RAW_"))
        self.assertNotEqual(first, identity_category_token("weather", "ขับรถเร็ว"))

    def test_direct_category_maps_and_unmapped_identity_fallback(self):
        self.assertEqual(map_raw_category("weather", "ฝนตก", {"ฝนตก": "WEATHER_RAI"}), "WEATHER_RAI")
        self.assertEqual(map_raw_category("weather", "มีหมอก/ควัน/ฝุ่น", {}), identity_category_token("weather", "มีหมอก/ควัน/ฝุ่น"))
        self.assertIsNone(map_raw_category("weather", "", {"": "WEATHER_MISSING"}))


if __name__ == "__main__":
    unittest.main()
