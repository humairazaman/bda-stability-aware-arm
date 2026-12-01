"""Synthetic checks for descriptive paired comparisons and locked prefixes."""

import pytest

from stability_aware_extension.comparison import ComparisonError, paired_contrasts, prefix_sensitivity


def test_paired_contrast_and_equal_fold_mean_are_descriptive():
    rows = [
        {"fold_id": "a", "method": "four_method:stability", "retention_fraction_of_k_eff": "0.8"},
        {"fold_id": "a", "method": "four_method:pooled_confidence", "retention_fraction_of_k_eff": "0.6"},
        {"fold_id": "b", "method": "four_method:stability", "retention_fraction_of_k_eff": "0.4"},
        {"fold_id": "b", "method": "four_method:pooled_confidence", "retention_fraction_of_k_eff": "0.5"},
    ]
    out = paired_contrasts(rows)
    means = next(row for row in out if row["fold_id"] == "EQUAL_FOLD_MEAN")
    assert means["retention_difference_reference_minus_comparison"] == pytest.approx(0.05)
    assert means["fold_count"] == 2
    assert means["interpretation"] == "descriptive_equal_fold_mean_no_significance_test"


def test_prefix_sensitivity_reuses_locked_ids_without_reordering():
    lock = {"folds": {"a": {"four_method_selected_rule_ids": {"stability": ["r2", "r1"]}}}}
    metrics = [
        {"fold_id": "a", "rule_id": "r2", "retained": "True", "evaluable": "True", "support": "0.1", "confidence": "0.8", "lift": "1.4"},
        {"fold_id": "a", "rule_id": "r1", "retained": "False", "evaluable": "False", "support": "0.0", "confidence": "null", "lift": "null"},
    ]
    out = prefix_sensitivity(lock, metrics, 1)
    assert out[0]["selected_count"] == 1
    assert out[0]["retained_count"] == 1
    assert out[0]["retention_fraction"] == 1.0


def test_prefix_budget_cannot_exceed_locked_selection():
    lock = {"folds": {"a": {"four_method_selected_rule_ids": {"stability": ["r1"]}}}}
    with pytest.raises(ComparisonError, match="exceeds locked list"):
        prefix_sensitivity(lock, [], 2)
