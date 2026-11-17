"""Exact-count unit tests for the S22 metric foundations; no mining is invoked."""

import unittest
from fractions import Fraction

from bda_arm.shared.metrics import MetricError, calculate_rule_metrics, validate_rule_sides


class MetricTests(unittest.TestCase):
    def test_manual_joint_support_confidence_and_lift(self):
        metrics = calculate_rule_metrics(4, 5, 2, 10)
        self.assertEqual(metrics["support"], Fraction(1, 5))
        self.assertEqual(metrics["confidence"], Fraction(1, 2))
        self.assertEqual(metrics["lift"], Fraction(1, 1))

    def test_zero_antecedent_and_consequent_denominators_are_null(self):
        metrics = calculate_rule_metrics(0, 0, 0, 10)
        self.assertEqual(metrics["support"], 0)
        self.assertIsNone(metrics["confidence"])
        self.assertIsNone(metrics["lift"])

    def test_impossible_joint_counts_and_empty_populations_are_rejected(self):
        with self.assertRaises(MetricError):
            calculate_rule_metrics(2, 3, 3, 10)
        with self.assertRaises(MetricError):
            calculate_rule_metrics(0, 0, 0, 0)

    def test_rule_sides_are_nonempty_and_disjoint(self):
        validate_rule_sides({"ROAD_HIG"}, {"SEVERITY_FATAL"})
        with self.assertRaises(MetricError):
            validate_rule_sides(set(), {"SEVERITY_FATAL"})
        with self.assertRaises(MetricError):
            validate_rule_sides({"TIME_T1"}, {"TIME_T1"})


if __name__ == "__main__":
    unittest.main()
