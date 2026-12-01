"""Synthetic tests for locked holdout metric and retention contracts."""

import pytest

from stability_aware_extension.evaluation import EvaluationError, exact_metrics, method_summary, rule_evaluation


FLOOR = {
    "min_antecedent_count": 20,
    "min_joint_count": 5,
    "min_support_numerator": 2,
    "min_support_denominator": 1000,
}


def test_exact_holdout_metrics_and_retention():
    result = rule_evaluation(1000, 100, 200, 50, FLOOR)
    assert result["support"] == 0.05
    assert result["confidence"] == 0.5
    assert result["lift"] == 2.5
    assert result["retained"] is True


def test_undefined_confidence_and_lift_are_not_retained():
    result = rule_evaluation(1000, 0, 200, 0, FLOOR)
    assert result["confidence"] is None
    assert result["lift"] is None
    assert result["evaluation_status"] == "UNDEFINED_METRIC"
    assert result["retained"] is False


def test_below_evidence_and_nonpositive_lift_are_separate():
    below = rule_evaluation(1000, 10, 200, 2, FLOOR)
    assert below["evaluation_status"] == "BELOW_EVIDENCE_FLOOR"
    no_lift = rule_evaluation(1000, 100, 500, 20, FLOOR)
    assert no_lift["evaluation_status"] == "LIFT_NOT_ABOVE_ONE"


def test_invalid_contingency_counts_are_rejected():
    with pytest.raises(EvaluationError, match="contingency-table"):
        exact_metrics(100, 80, 80, 20)


def test_empty_selection_is_infeasible_and_has_undefined_rates():
    summary = method_summary([], 0, None, 100, 0, 0, None)
    assert summary["status"] == "INFEASIBLE_EMPTY_SELECTION"
    assert summary["retention_fraction_of_k_eff"] is None
    assert summary["predictive_antecedent_coverage"] is None


def test_summary_records_signed_and_absolute_discovery_shifts():
    rule = {
        "evaluable": True,
        "support": 0.05,
        "confidence": 0.4,
        "lift": 1.8,
        "retained": True,
        "support_floor_qualified": True,
        "pooled_discovery_confidence": 0.5,
        "pooled_discovery_lift": 2.0,
    }
    summary = method_summary([rule], 1, 20, 100, 0, 0, None)
    assert summary["median_signed_confidence_shift"] == pytest.approx(-0.1)
    assert summary["median_absolute_confidence_shift"] == pytest.approx(0.1)
    assert summary["median_signed_lift_shift"] == pytest.approx(-0.2)
    assert summary["median_absolute_lift_shift"] == pytest.approx(0.2)
