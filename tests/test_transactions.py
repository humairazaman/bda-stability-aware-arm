"""Tests for one-hot and item-array integrity without executing a mining algorithm."""

import unittest

from bda_arm.shared.preprocessing import PreprocessingError, build_items, one_hot_values
from bda_arm.shared.transactions import validate_transaction_view


class TransactionTests(unittest.TestCase):
    def test_item_array_is_sorted_distinct_and_contains_severity_once(self):
        tokens = {"time": "TIME_T1", "weather": "WEATHER_RAI", "location": None}
        self.assertEqual(build_items(tokens, "FATAL"), ["SEVERITY_FATAL", "TIME_T1", "WEATHER_RAI"])

    def test_one_hot_marks_exact_category_and_keeps_missing_factor_zero(self):
        tokens = {"time": "TIME_T1", "weather": None}
        encoded = one_hot_values(tokens, ["TIME_T1", "WEATHER_RAI"])
        self.assertEqual(encoded, {"TIME_T1": 1, "WEATHER_RAI": 0})

    def test_view_validation_accepts_parity_with_separate_y(self):
        tokens = {"time": "TIME_T1", "weather": None}
        vocab = ["TIME_T1", "WEATHER_RAI"]
        items = build_items(tokens, "MAJOR")
        encoded = one_hot_values(tokens, vocab)
        validate_transaction_view(tokens, "MAJOR", vocab, items, encoded)

    def test_view_validation_rejects_feature_mismatch(self):
        with self.assertRaisesRegex(PreprocessingError, "Item array"):
            validate_transaction_view(
                {"time": "TIME_T1"}, None, ["TIME_T1", "TIME_T2"], [], {"TIME_T1": 0, "TIME_T2": 1}
            )

    def test_view_validation_rejects_nonbinary_features(self):
        with self.assertRaisesRegex(PreprocessingError, "exact binary"):
            validate_transaction_view({"time": "TIME_T1"}, None, ["TIME_T1"], ["TIME_T1"], {"TIME_T1": 2})


if __name__ == "__main__":
    unittest.main()
